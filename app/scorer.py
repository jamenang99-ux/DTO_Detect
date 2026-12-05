"""Rule-based verdict combination. Deterministic; no LLM, no weighted sum."""

from __future__ import annotations

Verdict = str  # clean | suspicious | dangerous

Heuristic = tuple[str, dict]


def combine(
    *,
    ti: str | None = None,
    hash_result: str | None = None,
    heuristics: list[Heuristic] | tuple[Heuristic, ...] = (),
    blocklisted: bool = False,
) -> tuple[str, list[str]]:
    """Apply the policy:
    - blocklist hit or TI/hash 'malicious' -> dangerous
    - heuristics alone can only raise clean -> suspicious, never dangerous
    - unknown file hash -> suspicious (hash-only checks cannot prove safety)
    """
    reasons: list[str] = []
    dangerous = False

    if blocklisted:
        reasons.append("blocklist_hit")
        dangerous = True
    if ti == "malicious":
        reasons.append("ti_malicious")
        dangerous = True
    elif ti == "suspicious":
        reasons.append("ti_suspicious")
    if hash_result == "malicious":
        reasons.append("hash_malicious")
        dangerous = True
    elif hash_result == "unknown":
        reasons.append("hash_unknown")

    reasons.extend(code for code, _params in heuristics)

    if dangerous:
        return "dangerous", reasons
    if ti == "suspicious" or heuristics or hash_result == "unknown":
        return "suspicious", reasons
    return "clean", reasons
