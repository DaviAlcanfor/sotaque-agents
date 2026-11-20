from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from agent_api.alphabet.curriculum import (
    LESSON_BATCH,
    curriculum,
    has_alphabet_track,
    intro_pt,
    question_front,
)
from agent_api.domain.languages import LANGUAGES
from agent_api.domain.models import ReviewCard
from agent_api.graph.state import TutorContext, TutorState

LATIN_REPLY = "{label} usa o alfabeto latino, o mesmo do português. Pode seguir com a conversa! 🎉"
ALL_SEEN = "🎉 Você já viu todos os {total} símbolos! Use /revisar para fixar."


async def alphabet_node(state: TutorState, runtime: Runtime[TutorContext]) -> dict[str, object]:
    """Lição determinística (sem LLM): apresenta o próximo lote e cria os cartões de prática."""
    learner = state["learner"]
    language = learner.language
    # pending_card_id=None: o comando abandona uma revisão em andamento
    if not has_alphabet_track(language):
        text = LATIN_REPLY.format(label=LANGUAGES[language].label)
        return {"messages": [AIMessage(text)], "reply": text, "pending_card_id": None}

    items = curriculum(language)
    start = learner.alphabet_learned
    batch = items[start : start + LESSON_BATCH]
    if not batch:
        text = ALL_SEEN.format(total=len(items))
        return {"messages": [AIMessage(text)], "reply": text, "pending_card_id": None}

    end = start + len(batch)
    lines = [f"📖 Símbolos {start + 1}–{end} de {len(items)}"]
    if start == 0:
        lines.insert(0, intro_pt(language))
    lines.append(
        "Veja as imagens abaixo. Quando quiser, /alfabeto traz os próximos"
        if end < len(items)
        else "Esses são os últimos! Use /revisar para praticar."
    )
    text = "\n\n".join(lines)

    now = runtime.context.now
    cards = [
        ReviewCard(
            user_id=learner.user_id,
            language=language,
            front=question_front(language, item),
            back=item.back,
            category="alphabet",
            symbol=item.symbol,
            due_at=now,  # já vence: /revisar pratica na hora
        )
        for item in batch
    ]
    await runtime.context.repository.add_cards(cards)
    updated = learner.model_copy(update={"alphabet_learned": end})
    await runtime.context.repository.save_profile(updated)
    return {
        "learner": updated,
        "messages": [AIMessage(text)],
        "reply": text,
        "pending_card_id": None,
        "lesson_symbols": [item.symbol for item in batch],
    }
