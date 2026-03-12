from app.services.chunking import normalize_text, split_text


def test_normalize_text() -> None:
    assert normalize_text(" hi\n\nthere ") == "hi\nthere"


def test_split_text() -> None:
    chunks = list(split_text("abcdefghij", chunk_size=4, overlap=1))
    assert chunks == ["abcd", "defg", "ghij"]
