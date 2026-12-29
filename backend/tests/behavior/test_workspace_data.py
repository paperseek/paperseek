from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
from fixtures.review_support import ROUTE, ReviewLLM, create_source, review_settings
from sqlalchemy import create_engine, text

from paperseek_app.review.execution import ReviewExecution
from paperseek_app.settings import ConnectionInput, DefaultsInput, SettingsError
from paperseek_community.credentials import EncryptedRunCredentialStore
from paperseek_community.workspace_settings import WorkspaceSettingsStore
from paperseek_community.api import create_app


class WorkspaceDataTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        directory = Path(self.temp.name)
        self.source = create_source(directory, 3)
        self.database = directory / "paperseek.db"
        app = create_app(self.database, deployment_settings=review_settings(), execution_resolver=None,
                         accept_submissions_without_worker=True,
                         review_execution_resolver=lambda *_: ReviewExecution(llm=ReviewLLM(), route=ROUTE))
        self.client = TestClient(app, base_url="http://localhost")
        self.client.__enter__()
        self.addCleanup(self.client.__exit__, None, None, None)

    def sql(self, statement, **values):
        engine = create_engine(f"sqlite:///{self.database}")
        try:
            with engine.begin() as connection:
                return connection.execute(text(statement), values).fetchall() if statement.lstrip().upper().startswith("SELECT") \
                    else connection.execute(text(statement), values)
        finally:
            engine.dispose()

    def create_review(self):
        response = self.client.post("/api/v1/reviews", headers={"Idempotency-Key": str(uuid4())}, json={
            "source_run_id": self.source.id, "paper_uids": ["fixed-001", "fixed-002"], "topic": "Compare",
            "language": "en", "length": "short", "section_count": 1})
        self.assertEqual(response.status_code, 201, response.text)

    def test_key_links_are_live_one_hop_and_limited_to_official_routes(self):
        store = WorkspaceSettingsStore(self.database, EncryptedRunCredentialStore(self.database))
        root = store.create_connection(ConnectionInput(kind="llm", provider="openrouter", api_key="original"))
        link = ConnectionInput(kind="embedding", provider="openrouter", key_source=root["id"])
        child = store.create_connection(link)
        self.assertEqual(child["key_source"], root["id"])
        self.assertNotIn("original", str(child))
        store.update_connection(root["id"], ConnectionInput(kind="llm", provider="openrouter", api_key="rotated"))
        self.assertEqual(store.connection_secret(child["id"])[1], "rotated")
        for patch in ({"provider": "openai"}, {"base_url": "https://other.example/v1"},
                      {"key_source": child["id"]}, {"api_key": "other"}):
            with self.assertRaises(SettingsError):
                store.create_connection(link.model_copy(update=patch))
        with self.assertRaises(SettingsError):
            store.delete_connection(root["id"])
        response = self.client.post("/api/v1/settings/connections/test", json={
            **link.model_dump(), "base_url": "https://other.example/v1"})
        self.assertEqual(response.status_code, 422)
        store.delete_connection(child["id"])
        store.delete_connection(root["id"])
        for action in ("test", "models"):
            response = self.client.post("/api/v1/settings/connections/" + action, json=link.model_dump())
            self.assertEqual(response.status_code, 404)
            self.assertEqual(response.json()["error"]["code"], "connection_not_found")

    def test_search_reuses_a_native_llm_without_copying_its_key(self):
        store = WorkspaceSettingsStore(self.database, EncryptedRunCredentialStore(self.database))
        deep = store.create_connection(ConnectionInput(kind="llm", provider="deepseek", api_key="original"))
        self.assertEqual(store.defaults()["search"], deep["id"])
        other = store.create_connection(ConnectionInput(kind="llm", provider="openai", api_key="second"))
        self.assertEqual(store.defaults()["search"], "")
        store.save_defaults(DefaultsInput(search=other["id"]))
        store.update_connection(other["id"], ConnectionInput(kind="llm", provider="openai", model="new", api_key="rotated"))
        route, key = store.connection_secret(store.defaults()["search"], "search")
        self.assertEqual((route["model"], key), ("new", "rotated"))
        public = self.client.get("/api/v1/settings").json()
        self.assertEqual(len(public["connections"]), 2)
        self.assertNotIn("rotated", str(public))
        store.update_connection(other["id"], ConnectionInput(kind="llm", provider="openai",
                                base_url="https://custom.example.org/v1", api_key="custom"))
        with self.assertRaises(SettingsError):
            store.save_defaults(DefaultsInput(search=other["id"]))
        with self.assertRaises(SettingsError):
            store.connection_secret(other["id"], "search")
        dedicated = store.create_connection(ConnectionInput(kind="search", provider="brave", api_key="own"))
        self.assertEqual(store.defaults()["search"], dedicated["id"])
        self.assertEqual(store.save_defaults(DefaultsInput(search=deep["id"]))["search"], deep["id"])

    def test_summary_counts_saved_records_and_running_tasks(self):
        self.create_review()
        summary = self.client.get("/api/v1/data/summary").json()
        self.assertEqual({key: summary[key] for key in ("searches", "analyses", "reviews", "active")},
                         {"searches": 1, "analyses": 0, "reviews": 1, "active": 0})
        self.assertTrue(summary["location"].endswith(Path(self.temp.name).name))

    def test_app_factory_applies_host_settings_and_compares_the_full_origin(self):
        settings = review_settings().model_copy(update={"allowed_hosts": frozenset({"papers.example"})})
        with TestClient(create_app(self.database, deployment_settings=settings), base_url="https://papers.example") as client:
            self.assertEqual(client.get("/health").status_code, 200)
            self.assertEqual(client.get("/health", headers={"Host": "unknown.example"}).status_code, 421)
            # POST is unsupported on /health (405) once the origin check passes.
            for origin, status in (("https://papers.example:443", 405), ("http://papers.example", 403),
                                   ("https://papers.example:8443", 403)):
                with self.subTest(origin=origin):
                    self.assertEqual(client.post("/health", headers={"Origin": origin}).status_code, status)

    def test_clearing_history_stops_running_tasks_first_then_deletes_everything(self):
        self.create_review()
        self.client.post("/api/v1/verification/history", json={"references": [{"row": 1, "raw": "PMID:42"}]})
        self.assertEqual(self.client.get("/api/v1/data/summary").json()["verifications"], 1)
        self.sql("UPDATE runs SET status='running' WHERE id=:id", id=self.source.id)
        stopping = self.client.post("/api/v1/data/history/clear").json()
        self.assertEqual((stopping["status"], stopping["active"]), ("stopping", 1))
        # Nothing is deleted while a task is still stopping.
        self.assertEqual(self.client.get("/api/v1/reviews").json()["total_count"], 1)
        self.assertTrue(self.sql("SELECT cancel_requested_at FROM runs WHERE id=:id", id=self.source.id)[0][0])
        self.sql("UPDATE runs SET status='cancelled' WHERE id=:id", id=self.source.id)
        cleared = self.client.post("/api/v1/data/history/clear").json()
        self.assertEqual(cleared, {"status": "cleared", "active": 0, "searches": 1, "analyses": 0, "reviews": 1, "verifications": 1})
        self.assertEqual(self.client.get("/api/v1/verification/history").json()["total_count"], 0)
        summary = self.client.get("/api/v1/data/summary").json()
        self.assertEqual([summary[key] for key in ("searches", "analyses", "reviews", "active")], [0, 0, 0, 0])
        self.assertEqual(self.client.get("/api/v1/history").json()["items"], [])

    def test_another_website_cannot_clear_history(self):
        self.create_review()
        # What a browser sends for a form on another site, a page on another local port, an old browser and a sandboxed frame.
        for headers in ({"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"},
                        {"Origin": "https://example.org"}, {"Origin": "null"}):
            with self.subTest(headers=headers):
                refused = self.client.post("/api/v1/data/history/clear", headers=headers)
                self.assertEqual((refused.status_code, refused.json()["error"]["code"]), (403, "cross_site_request"))
        self.assertEqual(self.client.get("/api/v1/reviews").json()["total_count"], 1)
        # The application's own page still can, with or without the newer header.
        for headers in ({"Sec-Fetch-Site": "same-origin", "Origin": "http://localhost"}, {"Origin": "http://localhost:80"}):
            with self.subTest(headers=headers):
                self.assertEqual(self.client.post("/api/v1/data/history/clear", headers=headers).json()["status"], "cleared")

    def test_saved_key_stays_with_its_provider_and_endpoint(self):
        url = "/api/v1/settings/connections"
        original = {"kind": "llm", "provider": "deepseek", "api_key": "original-test-key"}
        connection = self.client.post(url, json=original).json()
        url += "/" + connection["id"]
        self.assertEqual(self.client.put(url, json={"kind": "llm", "provider": "openai"}).status_code, 422)
        ollama = {"kind": "llm", "provider": "ollama", "base_url": "http://ollama:11434/v1"}
        self.assertFalse(self.client.put(url, json=ollama).json()["has_key"])
        self.assertTrue(self.client.put(url, json={**ollama, "api_key": "ollama-test-key"}).json()["has_key"])
        self.assertTrue(self.client.put(url, json={**ollama, "model": "another-model"}).json()["has_key"])
        moved = {**ollama, "base_url": "http://other-ollama:11434/v1", "api_key": None}
        self.assertFalse(self.client.put(url, json=moved).json()["has_key"])

    def test_invalid_connection_addresses_are_validation_errors(self):
        for base in ("http://[invalid", "http://ollama:bad/v1", "https://example.org:65536"):
            with self.subTest(base=base):
                response = self.client.post("/api/v1/settings/connections", json={
                    "kind": "llm", "provider": "ollama", "base_url": base})
                self.assertEqual(response.status_code, 422)
                self.assertEqual(response.json()["error"]["code"], "connection_base_url_invalid")

    def test_clearing_secrets_removes_connections_and_source_keys_only(self):
        created = self.client.post("/api/v1/settings/connections", json={
            "kind": "llm", "provider": "deepseek", "api_type": "openai_chat", "base_url": "https://api.deepseek.com",
            "model": "deepseek-flash", "api_key": "sk-workspace-test"})
        self.assertEqual(created.status_code, 201, created.text)
        saved = self.client.put("/api/v1/settings/sources/openalex", json={"api_key": "openalex-key", "options": {"openalex_email": "me@example.edu"}})
        self.assertEqual(saved.status_code, 204, saved.text)
        result = self.client.delete("/api/v1/settings/secrets")
        self.assertEqual(result.json(), {"connections": 1, "source_keys": 1, "proxies": 0})
        settings = self.client.get("/api/v1/settings").json()
        self.assertEqual(settings["connections"], [])
        openalex = next(item for item in settings["sources"] if item["id"] == "openalex")
        self.assertFalse(openalex["has_key"])
        self.assertEqual(openalex["options"]["openalex_email"], "me@example.edu")
        self.assertEqual(settings["defaults"]["search_llm"], "")
        # Search history is untouched.
        self.assertEqual(self.client.get("/api/v1/data/summary").json()["searches"], 1)


if __name__ == "__main__":
    unittest.main()
