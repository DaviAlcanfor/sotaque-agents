import base64
import io
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path

import httpx
import pytest
import respx

from agent_api.alphabet.curriculum import find_item
from agent_api.db.repository import SqlLearnerRepository
from agent_api.domain.exams import below_recommended, exams_for
from agent_api.domain.languages import Language
from agent_api.domain.levels import CefrLevel
from agent_api.domain.quiz import build_question
from agent_api.search.web import SonarSearch
from agent_api.tutor.handlers.exam import ExamFeedback, ExamTask
from agent_api.tutor.handlers.memory import Mnemonic
from agent_api.tutor.handlers.quiz import QUIZ_LENGTH
from conftest import FakeSearch
from test_conversations_api import _card, _onboarded, _say

FR, ZH, EN, AR = Language.FR, Language.ZH, Language.EN, Language.AR


def _options(text: str) -> dict[str, str]:
    return {
        line[0]: line[3:] for line in text.splitlines() if line[1:3] == ") " and line[0] in "ABCD"
    }


def _correct_letter_zh(text: str) -> str:
    symbol = text.split("🔤 ")[1][0]
    item = find_item(ZH, symbol)
    assert item is not None
    label = f"{item.name} ({item.hint_pt})"
    return next(letter for letter, option in _options(text).items() if option == label)


# ---------- quiz ----------


async def test_alphabet_quiz_runs_five_questions_with_image_and_score(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, ZH)
    await _say(client, "/alfabeto")
    await _say(client, "/alfabeto")

    reply = await _say(client, "/quiz")
    for number in range(1, QUIZ_LENGTH + 1):
        text = str(reply["text"])
        assert f"Pergunta {number}/{QUIZ_LENGTH}" in text and len(_options(text)) == 4
        images = reply["images"]
        assert isinstance(images, list) and len(images) == 1 and images[0]["caption"] == ""
        reply = await _say(client, _correct_letter_zh(text).lower())

    assert f"Você acertou {QUIZ_LENGTH}/{QUIZ_LENGTH}" in str(reply["text"])


async def test_quiz_wrong_answer_invalid_input_and_exit(
    client: httpx.AsyncClient,
    repo: SqlLearnerRepository,
    llm_script: dict,  # type: ignore[type-arg]
) -> None:
    from agent_api.domain.models import CorrectionResult

    await _onboarded(repo, ZH)
    await _say(client, "/alfabeto")
    question = str((await _say(client, "/quiz"))["text"])

    invalid = await _say(client, "talvez")
    assert "Responda com A, B, C ou D" in str(invalid["text"])  # a pergunta continua valendo

    right = _correct_letter_zh(question)
    wrong = next(letter for letter in "ABCD" if letter != right)
    after = str((await _say(client, wrong))["text"])
    assert after.startswith("❌ O certo era") and "Pergunta 2/5" in after

    left = await _say(client, "/sair")
    assert "saímos do modo prática" in str(left["text"])
    llm_script[CorrectionResult] = CorrectionResult(has_mistakes=False)
    chat = await _say(client, "Bonjour")  # voltou à conversa normal
    assert chat["text"] == "Nice! What did you do there?"


async def test_quiz_for_mistake_cards_needs_enough_distractors(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)
    await repo.add_cards([_card(FR, f"f{i}", f"réponse {i}") for i in range(3)])
    assert "Ainda não dá para montar um quiz" in str((await _say(client, "/quiz"))["text"])

    await repo.add_cards([_card(FR, "f4", "réponse 4")])
    question = str((await _say(client, "/quiz"))["text"])
    assert "Pergunta 1/5" in question and len(_options(question)) == 4


def test_build_question_alphabet_uses_curriculum_distractors() -> None:
    import random

    from agent_api.domain.models import ReviewCard

    card = ReviewCard(
        user_id="u",
        language=AR,
        front="x",
        back="ب = bā",
        symbol="ب",
        due_at=__import__("datetime").datetime.now(),
    )
    question = build_question(card, [], random.Random(1))
    assert question is not None
    assert len(set(question.options)) == 4 and "bā" in question.options
    assert question.options[question.correct_index] == "bā"


# ---------- macete (só em cartão teimoso) ----------


async def test_third_lapse_adds_a_mnemonic_but_first_does_not(
    client: httpx.AsyncClient,
    repo: SqlLearnerRepository,
    llm_script: dict,  # type: ignore[type-arg]
) -> None:
    from agent_api.tutor.handlers.review import Verdict

    await _onboarded(repo, FR)
    await repo.add_cards([_card(FR, "f", "je suis allé", lapses=2), _card(FR, "g", "j'ai mangé")])
    llm_script[Verdict] = Verdict(correct=False)
    llm_script[Mnemonic] = Mnemonic(tip_pt="Pense num 'sui' (sushi) indo a pé.")

    await _say(client, "/revisar")  # primeiro cartão vencido: o de 2 lapsos
    third = str((await _say(client, "erro"))["text"])
    assert "🧠 Macete: Pense num 'sui'" in third
    card = await repo.get_card(1)
    assert card is not None and card.lapses == 3

    first_lapse = str((await _say(client, "erro de novo"))["text"])  # segundo cartão: 1º lapso
    assert "🧠" not in first_lapse


# ---------- níveis ----------


async def test_level_command_shows_sets_and_rejects(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)
    assert "Nível atual: *A1*" in str((await _say(client, "/nivel"))["text"])
    assert "B2" in str((await _say(client, "/nivel b2"))["text"])
    assert (await repo.get_or_create("u1", FR)).level == CefrLevel.B2
    assert "Nível inválido" in str((await _say(client, "/nivel c2"))["text"])


# ---------- provas ----------


async def test_exam_selection_per_language_with_level_warning(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)
    listing = str((await _say(client, "/prova"))["text"])
    assert "DELF" in listing and "TOEFL" not in listing

    assert "Não conheço essa prova" in str((await _say(client, "/prova toefl"))["text"])
    ok = str((await _say(client, "/prova delf"))["text"])
    assert "Meta: *DELF*" in ok and "⚠️" not in ok  # DELF cobre A1
    assert (await repo.get_or_create("u1", FR)).exam == "delf"

    await repo.set_active_language("u1", EN)
    await repo.save_profile(
        (await repo.get_or_create("u1", EN)).model_copy(update={"onboarded": True})
    )
    warned = str((await _say(client, "/prova toefl"))["text"])
    assert "⚠️" in warned and "B2" in warned

    await repo.set_active_language("u1", AR)
    await repo.save_profile(
        (await repo.get_or_create("u1", AR)).model_copy(update={"onboarded": True})
    )
    assert "Ainda não há prova" in str((await _say(client, "/prova"))["text"])


def test_exam_catalog_covers_requested_languages() -> None:
    for language in (EN, FR, Language.ES, Language.IT, ZH):
        assert exams_for(language)
    assert exams_for(AR) == []
    toefl = exams_for(EN)[0]
    assert below_recommended(CefrLevel.A2, toefl) and not below_recommended(CefrLevel.B2, toefl)


async def test_mock_exam_generates_task_then_grades_the_next_message(
    client: httpx.AsyncClient,
    repo: SqlLearnerRepository,
    llm_script: dict,  # type: ignore[type-arg]
) -> None:
    await _onboarded(repo, FR)
    assert "/prova" in str((await _say(client, "/simulado"))["text"])  # sem prova definida

    await _say(client, "/prova delf")
    llm_script[ExamTask] = ExamTask(
        instructions_pt="Escreva um e-mail curto.",
        material="Vous écrivez à un ami pour l'inviter à dîner.",
    )
    llm_script[ExamFeedback] = ExamFeedback(
        task_fulfilment=4,
        coherence=3,
        vocabulary=3,
        grammar=2,
        strengths_pt=["Boa saudação"],
        improvements_pt=["Cuidado com o passé composé"],
        improved_version="Salut Paul, viens dîner chez moi samedi !",
    )

    task = str((await _say(client, "/simulado escrita"))["text"])
    assert "DELF · escrita" in task and "Vous écrivez" in task

    feedback = str((await _say(client, "Salut, tu viens dinner samedi"))["text"])  # a resposta
    assert "12/20" in feedback and "não oficial" in feedback and "Versão melhorada" in feedback

    llm_script_chat = await _say(client, "/simulado ouvir")
    assert "Escolha" in str(llm_script_chat["text"])  # seção inválida lista as opções


# ---------- criadores (busca na web) ----------


async def test_creators_command_passes_request_level_and_language_and_shows_sources(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, search: FakeSearch
) -> None:
    await _onboarded(repo, FR)

    reply = str(
        (await _say(client, "/criadores valorant, o equivalente do tck10 no Brasil"))["text"]
    )

    assert "Canal Exemplo" in reply and "https://youtube.com/@x" in reply and "Confira" in reply
    question = search.questions[-1]
    assert "French" in question and "A1" in question
    assert "valorant" in question and "tck10" in question


async def test_creators_refuses_answers_without_sources_and_survives_search_failure(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, search: FakeSearch
) -> None:
    from agent_api.search.web import SearchAnswer

    await _onboarded(repo, FR)
    search.answer = SearchAnswer("Alguns nomes inventados", [])
    assert "sem fontes" not in str((await _say(client, "/criadores jogos"))["text"])
    assert "Não consegui confirmar" in str((await _say(client, "/criadores jogos"))["text"])

    async def boom(system: str, question: str) -> SearchAnswer:
        raise httpx.ConnectError("sem rede")

    search.ask = boom  # type: ignore[method-assign]
    assert "A busca falhou" in str((await _say(client, "/criadores jogos"))["text"])


SONAR = "https://ai-gateway.vercel.sh/v1/chat/completions"


@respx.mock
async def test_sonar_search_reads_urls_from_text_citations_and_search_results() -> None:
    route = respx.post(SONAR).respond(
        json={
            "choices": [{"message": {"content": " Canal A: https://a.example/1. "}}],
            "citations": ["https://a.example/1", "javascript:alert(1)"],
            "search_results": [{"url": "https://b.example/2"}],
        }
    )
    respx.get(url__regex=r"https://[ab]\.example/.*").respond(200)
    async with httpx.AsyncClient() as http:
        answer = await SonarSearch(http).ask("sys", "pergunta")

    assert answer.text == "Canal A: https://a.example/1."
    # sem duplicata, sem esquema estranho e sem o ponto final colado na URL
    assert answer.sources == ["https://a.example/1", "https://b.example/2"]
    body = route.calls.last.request.content.decode()
    assert "perplexity/sonar" in body
    assert "Bearer test-key" in route.calls.last.request.headers["authorization"]


@respx.mock
async def test_sonar_search_cuts_citation_marks_glued_to_urls() -> None:
    text = "Wipr — https://www.twitch.tv/wipr[1] e Gotaga https://www.twitch.tv/gotaga[5]."
    respx.post(SONAR).respond(json={"choices": [{"message": {"content": text}}]})
    respx.get(url__regex=r"https://www\.twitch\.tv/.*").respond(200)
    async with httpx.AsyncClient() as http:
        answer = await SonarSearch(http).ask("sys", "pergunta")

    assert answer.sources == ["https://www.twitch.tv/wipr", "https://www.twitch.tv/gotaga"]


@respx.mock
async def test_sonar_search_drops_dead_links_but_keeps_unreachable_ones() -> None:
    text = "- Vivo: https://ok.example/a\n- Morto: https://gone.example/b\n- Bloqueado: https://slow.example/c"
    respx.post(SONAR).respond(json={"choices": [{"message": {"content": text}}]})
    respx.get("https://ok.example/a").respond(200)
    respx.get("https://gone.example/b").respond(404)
    respx.get("https://slow.example/c").mock(side_effect=httpx.ConnectTimeout("lento"))
    async with httpx.AsyncClient() as http:
        answer = await SonarSearch(http).ask("sys", "pergunta")

    assert "gone.example" not in answer.text and "gone.example" not in " ".join(answer.sources)
    assert answer.sources == ["https://ok.example/a", "https://slow.example/c"]
    assert "Vivo" in answer.text and "Bloqueado" in answer.text  # falha de rede não descarta


async def test_creators_reply_strips_citation_marks_and_does_not_repeat_inline_links(
    client: httpx.AsyncClient, repo: SqlLearnerRepository, search: FakeSearch
) -> None:
    from agent_api.search.web import SearchAnswer

    await _onboarded(repo, FR)
    search.answer = SearchAnswer(
        "Gotaga [1] https://twitch.tv/gotaga [3]", ["https://twitch.tv/gotaga"]
    )

    reply = str((await _say(client, "/criadores valorant"))["text"])

    assert "[1]" not in reply and "[3]" not in reply
    assert reply.count("https://twitch.tv/gotaga") == 1 and "Mais fontes" not in reply


# ---------- Anki, ajuda ----------


async def test_anki_export_builds_a_valid_apkg(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)
    assert "ainda não tem cartões" in str((await _say(client, "/anki"))["text"])

    await repo.add_cards(
        [_card(FR, 'Corrija: "je vais"', "je suis allé"), _card(FR, "f<b>", "b&c")]
    )
    reply = await _say(client, "/anki")

    files = reply["files"]
    assert isinstance(files, list) and files[0]["filename"] == "sotaque-fr.apkg"
    package = zipfile.ZipFile(io.BytesIO(base64.b64decode(files[0]["data_b64"])))
    with tempfile.TemporaryDirectory() as folder:
        package.extract("collection.anki2", folder)
        with closing(sqlite3.connect(Path(folder) / "collection.anki2")) as db:
            notes = db.execute("select flds from notes").fetchall()
    assert len(notes) == 2
    assert any("f&lt;b&gt;" in flds for (flds,) in notes)  # HTML escapado


async def test_help_and_unknown_commands_show_the_command_list(
    client: httpx.AsyncClient, repo: SqlLearnerRepository
) -> None:
    await _onboarded(repo, FR)
    for text in ("/ajuda", "/xyz"):
        reply = str((await _say(client, text))["text"])
        assert "*Comandos*" in reply and "/criadores" in reply and "/prova" in reply
        assert "/sair" in reply


@pytest.mark.parametrize("level", list(CefrLevel))
def test_every_level_has_guidance_in_the_tutor_prompt(level: CefrLevel) -> None:
    from agent_api.domain.levels import LEVEL_GUIDANCE
    from agent_api.domain.models import LearnerProfile
    from agent_api.prompts.tutor import build_tutor_prompt

    learner = LearnerProfile(user_id="u", language=FR, level=level)
    assert LEVEL_GUIDANCE[level] in build_tutor_prompt(learner, None)
