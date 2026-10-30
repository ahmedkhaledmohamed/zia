"""Context revision and task-review receipts, independent of provider calls."""

import json
from copy import deepcopy
from datetime import datetime
from hashlib import sha256

from gateway.services.profile_context import household_servings, normalize_profile

META = "_zia_context"
TASKS = ("meals", "routines")


class ContextConflict(ValueError):
    pass


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def metadata(profile):
    prefs = profile.get("preferences") or {}
    value = prefs.get(META) or {}
    if not isinstance(value, dict):
        raise TypeError("Stored context review metadata needs repair.")
    return value


def public_parts(profile):
    parts = {key: deepcopy(profile.get(key) or {}) for key in ("household", "schedule", "preferences")}
    parts["preferences"].pop(META, None)
    return parts


def revision(profile):
    return digest({**public_parts(profile), "version": metadata(profile).get("version", 0)})


def validate_members(profile):
    selected = {"household": profile.get("household"), "preferences": {}, "schedule": {}}
    household = normalize_profile(selected)["household"]
    count = household_servings(household)
    if not 1 <= count <= 24:
        raise ValueError("Review household members before continuing.")
    for kid in household.get("kids", []):
        age = kid.get("age_years")
        if type(age) not in (int, float) or not 0 <= age <= 120:
            raise ValueError("Review each child's age before continuing.")
    return household


def task_digest(profile, task):
    selected = deepcopy(profile)
    # Review only the context needed for this task; preserve other stored details.
    if task == "meals":
        selected["schedule"] = {}
    elif task == "routines":
        selected["preferences"] = {}
    normalized = normalize_profile(selected)
    household = validate_members(normalized)
    if task == "meals":
        relevant = {"household": household, "diet": normalized["preferences"]["diet"]}
    elif task == "routines":
        bedtime = normalized["schedule"]["bedtime"]
        for key in ("weekday", "weekend"):
            value = bedtime.get(key)
            if not isinstance(value, str):
                raise TypeError("Review weekday and weekend bedtime before continuing.")
            for pattern in ("%H:%M", "%I:%M %p"):
                try:
                    datetime.strptime(value.strip().upper(), pattern)
                    break
                except ValueError:
                    continue
            else:
                raise ValueError("Review weekday and weekend bedtime before continuing.")
        relevant = {"household": household, "bedtime": bedtime}
    else:
        raise ValueError("Unknown context review task.")
    return digest(relevant)


def snapshot(profile, receipt=None):
    result = deepcopy(profile)
    result.update(public_parts(profile))
    result["context_revision"] = revision(profile)
    reviews = metadata(profile).get("reviews", {})
    result["context_reviews"] = {}
    for task in TASKS:
        try:
            result["context_reviews"][task] = reviews.get(task) == task_digest(profile, task)
        except (TypeError, ValueError):
            result["context_reviews"][task] = False
    if receipt:
        result["context_write_receipt"] = {"request_id": receipt["request_id"],
            "applied_revision": receipt["applied_revision"],
            "is_current": receipt["applied_revision"] == result["context_revision"]}
    return result


def merge_context(profile, patch, reviewed=(), request_id=None, expected_revision=None):
    """Return a new row value, or an unchanged value for a recent confirmed replay."""
    current = deepcopy(profile)
    meta = metadata(current)
    operation = {"patch": patch, "reviewed": sorted(reviewed), "expected_revision": expected_revision}
    fingerprint = digest(operation)
    receipts = meta.get("receipts", [])
    if request_id:
        prior = next((r for r in receipts if r["request_id"] == str(request_id)), None)
        if prior:
            if prior["fingerprint"] != fingerprint:
                raise ContextConflict("This save identifier was already used for different details.")
            return current, prior, False
    if expected_revision is not None and revision(current) != expected_revision:
        raise ContextConflict("Household details changed elsewhere. Reload and review before saving.")
    for key in ("household", "schedule", "preferences"):
        if key in patch:
            incoming = deepcopy(patch[key])
            if key == "preferences":
                incoming.pop(META, None)  # Older clients cannot roll back server-owned review metadata.
            current[key] = {**(current.get(key) or {}), **incoming}
    for key in ("consent_ai", "consent_analytics", "pantry"):
        if key in patch:
            current[key] = {**(current.get(key) or {}), **patch[key]} if key == "pantry" else patch[key]
    if expected_revision is not None and "household" in patch:
        validate_members(current)
    changed = public_parts(current) != public_parts(profile)
    if changed or reviewed or request_id:
        meta = deepcopy(meta)
        meta["version"] = int(meta.get("version", 0)) + 1
        reviews = dict(meta.get("reviews", {}))
        for task in reviewed:
            reviews[task] = task_digest(current, task)
        meta["reviews"] = reviews
        current.setdefault("preferences", {})[META] = meta
    receipt = None
    if request_id:
        receipt = {"request_id": str(request_id), "fingerprint": fingerprint, "applied_revision": revision(current)}
        # Old receipts expire to a safe revision conflict, never a silent overwrite.
        meta["receipts"] = (receipts + [receipt])[-16:]
    return current, receipt, True
