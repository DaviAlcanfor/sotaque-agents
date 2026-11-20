"""Baixa os assets do ensino de alfabeto (fonte árabe e traços do chinês). Uso: python scripts/fetch_alphabet_assets.py"""

import json
import urllib.parse
import urllib.request
from pathlib import Path

ASSETS = Path(__file__).parent.parent / "services/agent-api/src/agent_api/alphabet/assets"
FONT_URL = "https://github.com/notofonts/notofonts.github.io/raw/main/fonts/NotoNaskhArabic/hinted/ttf/NotoNaskhArabic-Regular.ttf"
OFL_URL = "https://raw.githubusercontent.com/notofonts/arabic/main/OFL.txt"
STROKES_URL = "https://cdn.jsdelivr.net/npm/hanzi-writer-data@2.0.1/{char}.json"
# Mantenha igual a CHINESE_CHARACTERS em alphabet/curriculum.py.
CHARACTERS = "一二三十人大小口日月山水火木土女子我你他好学中爱"


def download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=30) as response:  # noqa: S310  # URLs fixas acima
        data: bytes = response.read()
        return data


def main() -> None:
    (ASSETS / "fonts").mkdir(parents=True, exist_ok=True)
    (ASSETS / "strokes").mkdir(parents=True, exist_ok=True)
    (ASSETS / "fonts/NotoNaskhArabic-Regular.ttf").write_bytes(download(FONT_URL))
    (ASSETS / "fonts/OFL.txt").write_bytes(download(OFL_URL))
    for char in CHARACTERS:
        raw = json.loads(download(STROKES_URL.format(char=urllib.parse.quote(char))))
        slim = {"strokes": raw["strokes"], "medians": raw["medians"]}  # só o que o render usa
        (ASSETS / f"strokes/{ord(char):x}.json").write_text(json.dumps(slim), encoding="utf-8")
    print(f"ok: fonte + {len(CHARACTERS)} caracteres")


if __name__ == "__main__":
    main()
