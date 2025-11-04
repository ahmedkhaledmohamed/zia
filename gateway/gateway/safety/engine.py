import os, re, json, yaml
from typing import Dict, Any, List

BASE_DIR = os.path.dirname(__file__)
POLICY_PATH = os.path.join(BASE_DIR, "policies.yaml")

def load_policies() -> dict:
    with open(POLICY_PATH, "r") as f:
        pol = yaml.safe_load(f)
    # interpolate templates
    med = os.getenv("SAFETY_MEDICAL_REFUSAL_TEXT", "I'm not able to provide medical guidance.")
    pol["refusals"] = {k: v.replace("{{MEDICAL_REFUSAL}}", med) for k, v in pol.get("refusals", {}).items()}
    return pol

_POLICIES = load_policies()

PII_REGEXES = [
    re.compile(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b"),  # phone-ish
    re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),  # email
    re.compile(r"\b\d{1,5}\s+[A-Za-z0-9.\s]+(?:Street|St|Road|Rd|Ave|Avenue|Blvd|Lane|Ln)\b", re.I),
]

def redact_pii(text: str) -> str:
    for rx in PII_REGEXES:
        text = rx.sub("[redacted]", text)
    return text

def precheck(domain: str, profile: Dict[str, Any], goal: str) -> Dict[str, Any]:
    """Return either {ok: True, goal_sanitized, allowed_models, allowed_tools} or {ok: False, refusal_text}"""
    if os.getenv("SAFETY_ENABLE","true").lower() != "true":
        return {"ok": True, "goal_sanitized": goal, "allowed_models": None, "allowed_tools": None}

    pol = _POLICIES["domains"].get(domain or "", {})
    goal_r = redact_pii(goal) if os.getenv("SAFETY_PII_REDACT","true").lower()=="true" else goal

    # disallowed content regexes
    for rule in pol.get("disallow_content", []):
        if re.search(rule["pattern"], goal, flags=re.I):
            ref = _POLICIES["refusals"][rule["refusal"]]
            return {"ok": False, "refusal_text": ref}

    # age gates (basic)
    ages = profile.get("kidsAges", [])
    if ages and "age_gates" in pol:
        for gate in pol["age_gates"]:
            for a in ages:
                if gate["min_age"] <= a <= gate["max_age"]:
                    for kw in gate.get("disallow_keywords", []):
                        if kw.lower() in goal.lower():
                            ref = _POLICIES["refusals"][gate["refusal"]]
                            return {"ok": False, "refusal_text": ref}

    return {
        "ok": True,
        "goal_sanitized": goal_r,
        "allowed_models": pol.get("allow_models"),
        "allowed_tools": pol.get("allow_tools"),
    }

def postcheck(domain: str, text_out: str) -> Dict[str, Any]:
    if os.getenv("SAFETY_ENABLE","true").lower() != "true":
        return {"ok": True, "text": text_out}
    # redact PII in final text as well
    return {"ok": True, "text": redact_pii(text_out)}
