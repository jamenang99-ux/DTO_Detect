from types import SimpleNamespace

from app.extract import extract_urls


def utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def test_extracts_url_entity_with_khmer_prefix():
    text = "សួស្តី នេះជាសម្រង់ចម្លែក https://example.com/វិភាគ"
    start = text.index("https://")
    entity = SimpleNamespace(type="url", offset=utf16_len(text[:start]), length=999)
    assert extract_urls(text, [entity]) == ["https://example.com/វិភាគ"]


def test_extracts_text_link_url():
    text = "click here"
    entity = SimpleNamespace(
        type="text_link", offset=0, length=0, url="https://evil.example/x"
    )
    assert extract_urls(text, [entity]) == ["https://evil.example/x"]


def test_extracts_bare_url_and_trailing_punctuation():
    urls = extract_urls("see https://example.com/a,b. next")
    assert urls == ["https://example.com/a,b"]


def test_deduplicates_and_handles_caption():
    text = "https://a.test one https://a.test two"
    urls = extract_urls(text, None, caption="https://b.test", caption_entities=None)
    assert urls == ["https://a.test", "https://b.test"]
