from collections.abc import Iterable


def normalize_text(text: str) -> str:
    return "\n".join(line.strip() for line in text.replace("\r", "").splitlines() if line.strip())


def split_text(text: str, chunk_size: int, overlap: int) -> Iterable[str]:
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")
    start = 0
    while start < len(text):
        end = start + chunk_size
        yield text[start:end]
        if end >= len(text):
            break
        start = end - overlap
