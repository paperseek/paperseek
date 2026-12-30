"""Provider wire formats for preliminary relevance scoring."""
from __future__ import annotations

import json

from paperseek_core.models import DecisionBatchResult, DecisionScore
from paperseek_core.http_retry import MODEL_ATTEMPTS
from paperseek_core.sources.http import AsyncHttpTransport, TRANSIENT_STATUSES


def decision_request(provider, base, model, state, questions, key):
    headers = {"Content-Type": "application/json"}
    if key:
        if provider == "google":
            headers["x-goog-api-key"] = key
        else:
            headers["Authorization"] = f"Bearer {key}"
    path = "decisions" if provider in {"openai", "google", "openrouter"} else "systemone"
    if provider in {"typesafe", "siliconflow", "custom"}:
        return f"{base}/{path}", headers, {"model": model, "state": state, "questions": questions}
    # Bibliographic IDs can contain punctuation. Use short, reversible question names.
    items = {}
    for i, question in enumerate(questions.values()):
        item = dict(question)
        item["instructions"] = json.dumps(item["instructions"], ensure_ascii=False)
        name = f"q{i}"
        if provider == "openai":
            item["name"] = name
            item["levels"] = [{"label": str(j), "description": level}
                              for j, level in enumerate(item.pop("criteria"))]
        items[name] = item
    data = {"model": model, "questions": list(items.values()) if provider == "openai" else items}
    data["input" if provider in {"google", "openai"} else "state"] = json.dumps(state, ensure_ascii=False)
    return f"{base}/{path}", headers, data


class SystemOneAdapter:
    def __init__(self, transport: AsyncHttpTransport, *, provider: str, model: str,
                 base_url: str, api_key: str) -> None:
        self.transport = transport
        self.provider = provider
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    async def score(self, state: dict, questions: dict) -> DecisionBatchResult:
        if not self.api_key.strip() and self.provider != "ollama":
            raise ValueError("A decision-model credential is required.")
        url, headers, data = decision_request(self.provider, self.base_url, self.model, state, questions, "")
        response, _ = await self.transport.request(
            self.provider, "POST", url, headers=headers, json=data,
            api_key=self.api_key, key_scope="decision:" + self.base_url,
            key_field="x-goog-api-key" if self.provider == "google" else "Authorization",
            timeout=60, attempts=MODEL_ATTEMPTS, retry_statuses=TRANSIENT_STATUSES,
        )
        response.raise_for_status()
        body = response.json()
        answers = body.get("answers")
        if self.provider == "openai" and isinstance(answers, list) and len(answers) == len(questions):
            answers = {a.get("name"): a for a in answers}
        if self.provider not in {"typesafe", "siliconflow", "custom"} and isinstance(answers, dict):
            names = {f"q{i}": key for i, key in enumerate(questions)}
            if set(answers) != set(names):
                raise ValueError("Decision answer names do not match the submitted batch.")
            answers = {names[k]: answer for k, answer in answers.items()}
        if not isinstance(answers, dict) or set(answers) != set(questions):
            raise ValueError("Decision answers must match every candidate exactly once.")
        scores = {}
        for key, answer in answers.items():
            if not isinstance(answer, dict) or answer.get("type") != "score":
                raise ValueError("Decision answers must use the Score primitive.")
            scores[key] = DecisionScore.model_validate({
                "score": answer.get("score"), "confidence": answer.get("confidence"),
            })
        usage = body.get("usage") or {}
        return DecisionBatchResult(
            scores=scores, model=body.get("model") or self.model,
            input_tokens=usage.get("input_tokens", 0), output_tokens=usage.get("output_tokens", 0),
        )
