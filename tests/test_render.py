from app.render import verdict_text


def test_hash_unknown_message_is_explicit_in_english():
    text = verdict_text("suspicious", "en", ["hash_unknown"])
    assert (
        "Not found in threat databases. This does not prove the file is safe." in text
    )


def test_hash_unknown_message_is_explicit_in_khmer():
    text = verdict_text("suspicious", "kh", ["hash_unknown"])
    assert "មិនមានក្នុងមូលដ្ឋានព័ត៌មានគ្រោះថ្នាក់ទេ" in text
    assert "មិនអានបានថាឯកសារមានសុវត្ថិភាពទេ" in text
