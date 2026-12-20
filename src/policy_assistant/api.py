"""HTTP API and web app."""

from __future__ import annotations

import json
import os
import time
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .agent import answer
from .corpus import ROLE_AUDIENCES, can_read
from .evals import REPORT
from .index import PolicyIndex
from .llm import MODEL, llm_available

WEB_DIR = Path(os.environ.get("WEB_DIR", Path(__file__).parent / "web"))
LLM_DAILY_LIMIT = int(os.environ.get("LLM_DAILY_LIMIT", "200"))
QUESTIONS_PER_HOUR = int(os.environ.get("QUESTIONS_PER_HOUR", "60"))

PERSONAS = [
    {"role": "employee", "name": "Sam Rivera", "title": "Warehouse lead"},
    {"role": "manager", "name": "Dana Okafor", "title": "Operations manager"},
    {"role": "hr", "name": "Lee Park", "title": "HR business partner"},
]

SUGGESTIONS = {
    "employee": [
        "How many vacation days do I get in my first year?",
        "I left my laptop on the train",
        "Can I paste customer shipment data into ChatGPT?",
        "How is severance calculated for a layoff?",
    ],
    "manager": [
        "What raise does an Exceeds rating get?",
        "Can I make an offer above the band midpoint?",
        "Who needs to approve a $30,000 purchase?",
    ],
    "hr": [
        "How is severance calculated for a layoff?",
        "Who investigates a complaint against a director?",
        "Can I bring my dog to the office?",
    ],
}


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    role: str = "employee"


def create_app(index: PolicyIndex | None = None) -> FastAPI:
    app = FastAPI(title="Halvorsen Policy Assistant", docs_url="/api/docs", openapi_url="/api/openapi.json")
    state = {"index": index, "llm_day": date.today(), "llm_calls": 0}
    recent: dict[str, deque] = defaultdict(deque)

    def get_index() -> PolicyIndex:
        if state["index"] is None:
            state["index"] = PolicyIndex()
        return state["index"]

    def ai_on() -> bool:
        if state["llm_day"] != date.today():
            state["llm_day"], state["llm_calls"] = date.today(), 0
        return llm_available() and state["llm_calls"] < LLM_DAILY_LIMIT

    def check_role(role: str) -> str:
        if role not in ROLE_AUDIENCES:
            raise HTTPException(400, f"Unknown role {role}")
        return role

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    @app.get("/api/config")
    def config():
        return {
            "company": "Halvorsen Logistics",
            "ai_enabled": ai_on(),
            "model": MODEL if llm_available() else None,
            "personas": PERSONAS,
            "suggestions": SUGGESTIONS,
        }

    @app.post("/api/ask")
    def ask(body: AskRequest, request: Request):
        role = check_role(body.role)
        ip = request.client.host if request.client else "?"
        window = recent[ip]
        now = time.time()
        while window and now - window[0] > 3600:
            window.popleft()
        if len(window) >= QUESTIONS_PER_HOUR:
            raise HTTPException(429, "Too many questions from this address. Try again in an hour.")
        window.append(now)
        use_llm = ai_on()
        if use_llm:
            state["llm_calls"] += 1
        t = time.perf_counter()
        result = answer(body.question.strip(), role, get_index(), use_llm).to_dict()
        result["latency_ms"] = round((time.perf_counter() - t) * 1000)
        return result

    @app.get("/api/policies")
    def policies(role: str = "employee"):
        role = check_role(role)
        return [
            {"id": d.id, "title": d.title, "owner": d.owner, "audience": d.audience, "updated": d.updated,
             "sections": [s.section for s in d.sections]}
            for d in get_index().documents
            if can_read(role, d.audience)
        ]

    @app.get("/api/policies/{doc_id}")
    def policy(doc_id: str, role: str = "employee"):
        role = check_role(role)
        doc = next((d for d in get_index().documents if d.id == doc_id), None)
        if doc is None or not can_read(role, doc.audience):
            raise HTTPException(404, "Policy not found")  # same answer whether it exists or not
        return {"id": doc.id, "title": doc.title, "owner": doc.owner, "audience": doc.audience, "updated": doc.updated,
                "sections": [{"id": s.id, "section": s.section, "text": s.text} for s in doc.sections]}

    @app.get("/api/evals")
    def evals():
        if not REPORT.exists():
            raise HTTPException(404, "No eval report yet. Run `policy-assistant eval`.")
        return json.loads(REPORT.read_text())

    if WEB_DIR.exists():
        app.mount("/assets", StaticFiles(directory=WEB_DIR / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            file = WEB_DIR / path
            if path and file.is_file() and WEB_DIR in file.resolve().parents:
                return FileResponse(file)
            return FileResponse(WEB_DIR / "index.html")

    return app


def app_factory() -> FastAPI:
    return create_app()
