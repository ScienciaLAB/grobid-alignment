import re
import unicodedata


def normalize_text_full(t: str) -> str:
    """Full text normalization: NFKC, lowercase, remove citations, collapse whitespace."""
    t = unicodedata.normalize("NFKC", t)
    t = t.lower()
    t = re.sub(r"\[\d+(?:,\s*\d+)*\]", "", t)
    t = re.sub(r"\(ref\.\s*\d+\)", "", t)
    return re.sub(r"\s+", " ", t).strip()


def normalize_text_light(t: str) -> str:
    """Light text normalization: NFKC, collapse whitespace (no lowercasing)."""
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def normalize_section_title(title: str) -> str:
    """Normalize section titles by removing markers and numbering."""
    title = re.sub(r"[\[\]#]", "", title)
    title = re.sub(r"^\s*\d+(\.\d+)*\s*\.\s*", "", title)
    return title.strip().lower()


def normalize_header(text: str) -> str:
    """Normalize section headers to catch formatting variants."""
    text = text.strip()
    text = re.sub(r"[■•▪◦]", "", text)
    text = re.sub(r"[*#_`]", "", text)
    text = re.sub(
        r"^\s*(\(?[IVXLCDM]+\)?\.|\d+(\.\d+)*\.?)\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\s+", " ", text).strip().upper()
    text = text.rstrip(":")
    return text


def normalize_doi(doi):
    """Normalize a DOI string for comparison."""
    return doi.strip().lower().rstrip(".;,")


def remove_punctuation(text: str) -> str:
    """Remove all punctuation from text."""
    import string

    return text.translate(str.maketrans("", "", string.punctuation))
