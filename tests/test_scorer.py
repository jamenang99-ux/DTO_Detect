from app.scorer import combine


def test_blocklist_is_dangerous():
    verdict, reasons = combine(blocklisted=True)
    assert verdict == "dangerous"
    assert "blocklist_hit" in reasons


def test_threat_intel_malicious_is_dangerous():
    verdict, reasons = combine(ti="malicious")
    assert verdict == "dangerous"
    assert "ti_malicious" in reasons


def test_heuristics_never_reach_dangerous():
    heuristics = [("punycode", {}), ("brand_lookalike", {}), ("tld_risk", {})]
    verdict, reasons = combine(ti="clean", heuristics=heuristics)
    assert verdict == "suspicious"
    assert set(reasons) == {"punycode", "brand_lookalike", "tld_risk"}


def test_clean_when_no_signals():
    assert combine(ti="clean") == ("clean", [])


def test_unknown_hash_is_suspicious():
    verdict, reasons = combine(hash_result="unknown")
    assert verdict == "suspicious"
    assert "hash_unknown" in reasons


def test_hash_malicious_is_dangerous():
    verdict, reasons = combine(hash_result="malicious")
    assert verdict == "dangerous"
    assert "hash_malicious" in reasons
