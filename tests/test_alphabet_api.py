import base64

import httpx

from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.languages import Language
from agent_api.domain.models import Mission
from agent_api.tutor.handlers.review import Verdict  # noqa: F401  (garante o schema registrado)
from conftest import HEADERS
from test_conversations_api import _card, _onboarded, _say

AR, ZH, FR = Language.AR, Language.ZH, Language.FR


def _is_png(b64: str) -> bool:
    return base64.b64decode(b64)[:8] == b"\x89PNG\r\n\x1a\n"


async def test_alphabet_command_teaches_next_batch_with_captioned_images(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, AR)

    first = await _say(client, "/alfabeto")

    assert "Alfabeto árabe" in str(first["text"]) and "1–3 de 28" in str(first["text"])
    images = first["images"]
    assert isinstance(images, list) and len(images) == 3
    assert all(_is_png(i["png_b64"]) for i in images)
    assert "alif" in images[0]["caption"] and "bayt" in images[1]["caption"]
    assert (await repo.get_or_create("u1", AR)).alphabet_learned == 3

    second = await _say(client, "/alfabeto")  # sem a introdução, próximo lote
    assert "Alfabeto árabe" not in str(second["text"]) and "4–6 de 28" in str(second["text"])
    assert (await repo.get_or_create("u1", AR)).alphabet_learned == 6


async def test_alphabet_cards_are_practiced_with_image_and_no_caption(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, ZH)
    await _say(client, "/alfabeto")  # 一 二 三

    question = await _say(client, "/revisar")
    assert "🔤 一" in str(question["text"])
    images = question["images"]
    assert isinstance(images, list) and len(images) == 1 and images[0]["caption"] == ""

    wrong = await _say(client, "dois")
    assert str(wrong["text"]).startswith("❌ O certo era: 一 = yī")
    # o cartão errado volta para a caixa 1; segue para o próximo cartão pendente
    assert "🔤" in str(wrong["text"]) and len(wrong["images"]) == 1  # type: ignore[arg-type]

    # alfabeto não vira "erro" no progresso
    assert await repo.mistake_counts("u1", ZH) == {}


async def test_correct_alphabet_answer_is_graded_without_llm(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, AR)
    await _say(client, "/alfabeto")
    await _say(client, "/revisar")

    right = await _say(client, "alif")  # primeiro cartão: ا; nenhuma saída de LLM configurada

    assert str(right["text"]).startswith("✅ Correto!")
    card = await repo.get_card(1)
    assert card is not None and card.box == 2


async def test_latin_language_explains_there_is_no_alphabet_track(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)

    reply = await _say(client, "/alfabeto")

    assert "alfabeto latino" in str(reply["text"]) and reply["images"] == []


async def test_alphabet_finishes_and_progress_shows_it(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, ZH)
    for _ in range(8):  # 24 símbolos / 3 por lote
        await _say(client, "/alfabeto")

    done = await _say(client, "/alfabeto")
    assert "todos os 24" in str(done["text"]) and done["images"] == []

    progress = (await client.get("/v1/learners/u1/progress", headers=HEADERS)).json()
    assert progress["alphabet_progress"] == "24/24"


async def test_command_abandons_a_pending_review_card(
    client: httpx.AsyncClient,
    repo: SqlLearnerRepository,
    llm_script: dict,  # type: ignore[type-arg]
) -> None:
    await _onboarded(repo, FR)
    await repo.add_cards([_card(FR, "f", "je suis allé")])
    llm_script[Mission] = Mission(title="Jeu", task="Décris.", hint_pt="Dica")

    await _say(client, "/revisar")  # cartão pendente
    mission = await _say(client, "/missao")  # antes: "/missao" era corrigido como resposta
    assert "Décris." in str(mission["text"])

    card = await repo.get_card(1)
    assert card is not None and card.box == 1  # não foi avaliado
