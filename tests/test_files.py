import hashlib

import pytest

from app.files import FileTooLarge, HashSink


def test_hash_sink_matches_hashlib():
    sink = HashSink(1024)
    sink.write(b"hello ")
    sink.write(b"world")
    assert sink.size == 11
    assert sink.hexdigest == hashlib.sha256(b"hello world").hexdigest()


def test_hash_sink_rejects_oversized_input():
    sink = HashSink(5)
    sink.write(b"12345")
    with pytest.raises(FileTooLarge):
        sink.write(b"6")
