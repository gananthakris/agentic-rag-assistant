"""Offline query rewriting: map everyday words to the vocabulary the policies use.

Used when retrieval grades weak and no model is available to rewrite the query.
"""

from __future__ import annotations

import re

SYNONYMS = {
    r"\bvacation|holiday days|days off|time off\b": "paid time off PTO",
    r"\bmaternity|paternity|baby|newborn|adopt\w*\b": "parental leave birthing non-birthing parent",
    r"\bdad|father|mom|mother(?! in law)\b": "parent",
    r"\bsick (mother|father|parent|child|kid|spouse|partner|wife|husband)|look after|take care of\b": "caregiver leave family member serious health condition",
    r"\bchatgpt|gpt|copilot|gemini|claude|llm|ai\b": "approved AI tools",
    r"\bside business|side hustle|second job|moonlight\w*\b": "outside job conflict of interest disclose",
    r"\blost|stolen|left .* (laptop|phone)|missing laptop\b": "lost or stolen device report IT",
    r"\bwfh|(work|working|days) from home\b": "hybrid schedule days a week office",
    r"\bwork from (another country|abroad|portugal|spain|india|mexico|canada)\b": "working from another country location",
    r"\bboss\b": "manager",
    r"\bwine|beer|alcohol|drinks?|bar tab\b": "alcohol reimbursed client dinners",
    r"\b(in|into|at) the office|office days|come in\b": "hybrid schedule anchor days in office",
    r"\bwho (do|should|can) i (tell|contact|report|call)|who to (tell|call)\b": "how to report",
    r"\bfired|let go|laid off|layoff\b": "termination severance separation",
    r"\braise|pay rise|salary increase\b": "merit raise compensation",
    r"\bgift|tickets|present\b": "gifts and entertainment vendor",
    r"\b2fa|two[- ]factor|text message code|sms\b": "multi-factor authentication MFA",
    r"\btruck|van|car\b": "fleet vehicle driver",
    r"\bboots|vest|helmet|gloves\b": "personal protective equipment PPE",
    r"\bbuy|purchase|spend\b": "purchase order approval limits",
    r"\bhealth plan|insurance|wife|husband|married\b": "benefits enrollment qualifying life event",
}


def rewrite(query: str) -> str | None:
    # Wrap every pattern so each alternative matches whole words only ("vest" must not match "investigate").
    extra = [term for pattern, term in SYNONYMS.items() if re.search(rf"\b(?:{pattern})\b", query, re.I)]
    return f"{query} {' '.join(extra)}" if extra else None
