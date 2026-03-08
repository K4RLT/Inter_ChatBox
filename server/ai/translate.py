# server/ai/translate.py
import argostranslate.package
import argostranslate.translate

_installed_pairs: set = set()
_cache: dict = {}


def ensure_language_pair(from_code: str, to_code: str):
    """Download and install a language pair if not already installed."""
    pair_key = f"{from_code}-{to_code}"
    if pair_key in _installed_pairs:
        return

    print(f"[Translate] Checking language pair: {pair_key}")
    argostranslate.package.update_package_index()
    available = argostranslate.package.get_available_packages()

    match = next(
        (p for p in available if p.from_code == from_code and p.to_code == to_code),
        None
    )

    if match:
        print(f"[Translate] Installing {pair_key}...")
        argostranslate.package.install_from_path(match.download())
        _installed_pairs.add(pair_key)
        print(f"[Translate] {pair_key} ready.")
    else:
        print(f"[Translate] WARNING: No package found for {pair_key}")


def translate(text: str, from_code: str, to_code: str) -> str:
    """
    Translate text from one language to another.
    Returns translated string.
    """
    if not text.strip():
        return ""

    # Return early if same language
    if from_code == to_code:
        return text

    # Check cache first
    cache_key = f"{from_code}:{to_code}:{text}"
    if cache_key in _cache:
        return _cache[cache_key]

    ensure_language_pair(from_code, to_code)

    result = argostranslate.translate.translate(text, from_code, to_code)

    # Cache it (limit cache size)
    if len(_cache) < 500:
        _cache[cache_key] = result

    return result
