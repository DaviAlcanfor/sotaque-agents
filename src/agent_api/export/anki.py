import html
import tempfile
import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Final

import genanki  # type: ignore[import-untyped]  # genanki não publica tipos

from agent_api.domain.models import ReviewCard

MODEL_ID: Final = 1_607_392_319  # fixo: reexportar atualiza o mesmo tipo de nota no Anki
DECK_ID_BASE: Final = 2_059_400_110

_MODEL: Final = genanki.Model(
    MODEL_ID,
    "Sotaque (frente/verso)",
    fields=[{"name": "Frente"}, {"name": "Verso"}],
    templates=[
        {
            "name": "Cartão",
            "qfmt": "{{Frente}}",
            "afmt": "{{FrontSide}}<hr id=answer>{{Verso}}",
        }
    ],
)


def _html(text: str) -> str:
    return html.escape(text).replace("\n", "<br>")


def build_apkg(language_code: str, language_label: str, cards: Sequence[ReviewCard]) -> bytes:
    """Baralho .apkg com os cartões do idioma. O Anki guarda o agendamento; aqui só frente/verso."""
    deck_id = DECK_ID_BASE + (zlib.crc32(language_code.encode()) & 0xFFFF)
    deck = genanki.Deck(deck_id, f"Sotaque · {language_label}")
    for card in cards:
        deck.add_note(
            genanki.Note(
                model=_MODEL,
                fields=[_html(card.front), _html(card.back)],
                guid=genanki.guid_for(card.user_id, card.card_id, language_code),
            )
        )
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "deck.apkg"
        genanki.Package(deck).write_to_file(str(path))

        return path.read_bytes()
