import base64
import io

import pytest
from PIL import Image

from agent_api.alphabet.curriculum import (
    ARABIC_LETTERS,
    CHINESE_CHARACTERS,
    check_answer,
    curriculum,
    has_alphabet_track,
    lesson_caption,
)
from agent_api.alphabet.render import ASSETS, arabic_forms_of, render_symbol
from agent_api.domain.languages import LANGUAGES, AlphabetKind, Language

AR, ZH = Language.AR, Language.ZH


def _png(b64: str) -> Image.Image:
    return Image.open(io.BytesIO(base64.b64decode(b64)))


def test_arabic_and_chinese_are_different_alphabet_and_the_rest_latin() -> None:
    different = {
        lang for lang, spec in LANGUAGES.items() if spec.alphabet is AlphabetKind.DIFFERENT
    }
    assert different == {AR, ZH}
    for latin in (Language.EN, Language.FR, Language.ES, Language.IT):
        assert not has_alphabet_track(latin) and curriculum(latin) == ()


def test_curriculum_sizes_and_unique_symbols() -> None:
    assert len(ARABIC_LETTERS) == 28 and len(CHINESE_CHARACTERS) == 24
    for items in (ARABIC_LETTERS, CHINESE_CHARACTERS):
        assert len({i.symbol for i in items}) == len(items)


def test_every_chinese_character_has_stroke_data() -> None:
    missing = [
        c.symbol
        for c in CHINESE_CHARACTERS
        if not (ASSETS / "strokes" / f"{ord(c.symbol):x}.json").exists()
    ]
    assert missing == []


def test_arabic_forms_come_from_unicode_presentation_forms() -> None:
    assert len(arabic_forms_of("ب")) == 4  # liga dos dois lados
    assert len(arabic_forms_of("ا")) == 2  # alif só tem isolada e final
    assert len({*arabic_forms_of("ب")}) == 4


@pytest.mark.parametrize("item", ARABIC_LETTERS, ids=lambda i: i.name)
def test_every_arabic_letter_renders_a_non_blank_png(item: object) -> None:
    image = _png(render_symbol(AR, item.symbol))  # type: ignore[attr-defined]
    assert image.format == "PNG" and image.height == 240
    assert image.convert("L").getextrema()[0] < 100  # tem tinta escura


@pytest.mark.parametrize("item", CHINESE_CHARACTERS, ids=lambda i: i.name)
def test_every_chinese_character_renders_stroke_grid(item: object) -> None:
    image = _png(render_symbol(ZH, item.symbol))  # type: ignore[attr-defined]
    assert image.format == "PNG" and image.width <= 800  # até 4 quadros de 200px por linha
    assert image.convert("L").getextrema()[0] < 100


def test_latin_language_has_no_images() -> None:
    with pytest.raises(ValueError):
        render_symbol(Language.FR, "a")


@pytest.mark.parametrize(
    ("language", "symbol", "answer", "expected"),
    [
        (ZH, "好", "hao", True),
        (ZH, "好", "Hǎo", True),
        (ZH, "好", "hao3", True),
        (ZH, "好", "bom", True),
        (ZH, "好", "ni", False),
        (ZH, "女", "nü", True),
        (ZH, "水", "AGUA", True),
        (AR, "ب", "ba", True),
        (AR, "ب", "Baa", True),
        (AR, "ب", "b", True),
        (AR, "ع", "ʿayn", True),
        (AR, "ع", "ain", True),
        (AR, "ب", "ta", False),
        (AR, "ب", "  ", False),
    ],
)
def test_check_answer_is_lenient_about_accents_and_tones(
    language: Language, symbol: str, answer: str, expected: bool
) -> None:
    assert check_answer(language, symbol, answer) is expected


def test_lesson_caption_has_the_answer_but_is_per_language() -> None:
    ba = lesson_caption(AR, ARABIC_LETTERS[1])
    assert "bā" in ba and "bayt" in ba and "isolada" in ba
    hao = lesson_caption(ZH, next(c for c in CHINESE_CHARACTERS if c.symbol == "好"))
    assert "hǎo" in hao and "bom" in hao
