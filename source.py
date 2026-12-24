"""Fetch the original UCI archive once, or verify a local copy."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
SHA256 = "f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b"


def archive():
    path = ROOT / "data" / "shop.zip"
    if path.exists():
        content = path.read_bytes()
    else:
        with urlopen(URL, timeout=180) as response:
            content = response.read()
    if hashlib.sha256(content).hexdigest() != SHA256:
        raise ValueError(f"Unexpected data in {path.name}. Check the UCI release.")
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(content)
    return path
