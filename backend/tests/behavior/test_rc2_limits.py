import asyncio
from contextlib import AsyncExitStack
import unittest
from unittest.mock import AsyncMock

import httpx

from paperseek_core.sources.contracts import SourceError
from paperseek_core.sources.crossref import CrossrefSource
from paperseek_core.sources.http import AsyncHttpTransport
from paperseek_core.sources.nssd import NssdSource
from paperseek_core.sources.rate_limit import SourceRateLimit, reset_source_rate_limits
from paperseek_core.verification.books import _download
from paperseek_core.verification.lookup import create_lookup
from paperseek_app.verification import _batch_clients, verification_client


def gate(source, path="", headers=None):
    return SourceRateLimit(source, "https://api.example.org/works" + path, {}, headers or {})


class SourceLimits(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        reset_source_rate_limits()
        self.addCleanup(reset_source_rate_limits)

    async def test_clients_are_reused_within_a_batch_only_and_closed_on_exit(self):
        async def batch():
            async with AsyncExitStack() as stack:
                _batch_clients.set((stack, {}))
                async with verification_client(httpx.AsyncClient) as first:
                    async with verification_client(httpx.AsyncClient) as second:
                        self.assertIs(first, second)
                    async with verification_client(httpx.AsyncClient, "other-policy") as separate:
                        self.assertIsNot(first, separate)
                self.assertFalse(first.is_closed)
            self.assertTrue(first.is_closed)
            self.assertTrue(separate.is_closed)
            return first

        left, right = await asyncio.gather(batch(), batch())
        self.assertIsNot(left, right)

    async def test_waiters_recheck_cooldown_before_send(self):
        gate1 = gate("nssd")
        async with gate1.sending(1, asyncio.sleep):
            pass
        waits = []

        async def delay(seconds):
            waits.append(seconds)
            if len(waits) == 1:
                gate1.observe(httpx.Response(429, headers={"Retry-After": "3"}), 1)

        async with gate("nssd").sending(1, delay):
            pass
        self.assertEqual(len(waits), 2)
        self.assertGreater(sum(waits), 2.9)

    async def test_polite_title_and_doi_have_separate_rates_but_share_capacity(self):
        headers = {"User-Agent": "paperseek (mailto:contact@example.org)"}
        search = gate("crossref", headers=headers)
        doi = gate("crossref", "/10.1234/sample", headers)
        self.assertIs(search.window, doi.window)
        self.assertNotEqual(search.scope, doi.scope)
        self.assertGreaterEqual(search.interval, 1 / 3)
        self.assertGreaterEqual(doi.interval, 0.1)
        self.assertLess(doi.interval, search.interval)
        self.assertEqual(doi.capacity, 3)
        self.assertGreaterEqual(gate("crossref").interval, 1)
        self.assertEqual(gate("crossref").capacity, 1)
        self.assertGreaterEqual(gate("crossref", "/10.1234/test").interval, 0.2)
        self.assertEqual(gate("nssd").interval, 0.5)

    async def test_capacity_released_on_cancel_and_across_clients(self):
        for source, limit in (("nssd", 2), ("datacite", 2), ("crossref", 3)):
            blocked = asyncio.Event()
            peak = active = 0

            async def hold():
                nonlocal peak, active
                limiter = gate(source, headers={"User-Agent": "paperseek (mailto:contact@example.org)"})
                limiter.interval = 0
                async with limiter.sending(1, asyncio.sleep):
                    active += 1
                    peak = max(peak, active)
                    try:
                        await blocked.wait()
                    finally:
                        active -= 1

            tasks = [asyncio.create_task(hold()) for _ in range(5)]
            await asyncio.sleep(0.08)
            tasks[0].cancel()
            await asyncio.sleep(0.1)
            blocked.set()
            await asyncio.wait_for(asyncio.gather(*tasks, return_exceptions=True), 2)
            self.assertEqual(peak, limit)
            self.assertEqual(active, 0)
            self.assertEqual(gate(source, headers={"User-Agent": "paperseek (mailto:contact@example.org)"}).window.active, 0)

    async def test_shared_cooldowns_and_recovery(self):
        for source in ("nssd", "datacite"):
            one, two = gate(source), gate(source)
            one.observe(httpx.Response(503, headers={"Retry-After": "3"}), 1)
            wait = AsyncMock()
            async with two.sending(1, wait):
                pass
            self.assertGreater(wait.await_args.args[0], 2.8)
            two.observe(httpx.Response(200), 1)
            self.assertEqual(one.window.failures, 0)
        cr = gate("crossref")
        cr.observe(httpx.Response(429, headers={"Retry-After": "4"}), 1)
        wait = AsyncMock()
        async with gate("crossref", "/10.1000/example").sending(1, wait):
            pass
        self.assertGreater(wait.await_args.args[0], 3.8)

    async def test_nssd_connect_timeout_and_shared_timeout_backoff(self):
        requests = []

        def handle(request):
            requests.append(request)
            raise httpx.ConnectTimeout("failed")

        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            transport = AsyncHttpTransport(client=client, sleep=AsyncMock())
            lookup = create_lookup(lambda _: NssdSource(transport=transport))
            with self.assertRaises(SourceError) as error:
                await lookup("nssd", "title", "test")
            self.assertIn("timeout", error.exception.failure_kind.value)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0].extensions["timeout"]["connect"], 4)
        self.assertEqual(SourceRateLimit("nssd", NssdSource.BASE_URL, {}, {}).window.failures, 2)

    async def test_contact_is_scoped_to_trusted_services(self):
        requests = []

        def handle(request):
            requests.append(request)
            return httpx.Response(404)

        email = "contact@example.org"
        async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
            lookup = create_lookup(lambda _: CrossrefSource(transport=AsyncHttpTransport(client=client), email=email))
            await lookup("crossref", "doi", "10.1000/sample")
            await _download(client, "https://openlibrary.org/books/OL123M", email)
            await _download(client, "https://books.google.com/books?id=abc", email)
        self.assertEqual(requests[0].url.params["mailto"], email)
        self.assertEqual(requests[0].extensions["paperseek_attempt"], 1)
        self.assertGreaterEqual(requests[0].extensions["paperseek_queue_ms"], 0)
        self.assertIn(email, requests[1].headers["User-Agent"])
        self.assertNotIn(email, str(requests[2].headers))
