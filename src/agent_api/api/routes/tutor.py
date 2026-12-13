import base64
import binascii

from fastapi import APIRouter, Depends, HTTPException, status

from agent_api.api.deps import HttpDep, SttDep, require_internal_key
from agent_api.audio.realtime import RealtimeUnavailableError, create_live_session
from agent_api.domain.models import LearnerProfile, Mission
from agent_api.domain.pending import ChatLine
from agent_api.llm.agents import (
    correction_agent,
    mission_agent,
    mnemonic_agent,
    translation_agent,
    tutor_agent,
)
from agent_api.llm.factory import to_model_messages
from agent_api.llm.outputs import Mnemonic, Translation
from agent_api.prompts.context import prompt_context
from agent_api.schemas.tutor import (
    CallCorrectionIn,
    CallCorrectionOut,
    LiveContext,
    LiveSession,
    MissionIn,
    MnemonicIn,
    TranscriptionIn,
    TranscriptionOut,
    TranslationIn,
    TurnContext,
    TurnProposal,
)

router = APIRouter(tags=["tutor"], dependencies=[Depends(require_internal_key)])


@router.post("/tutor/turns")
async def post_turn(body: TurnContext) -> TurnProposal:
    """Corrige a fala e continua a conversa, como `Correct` → `Converse`, sem banco: quem
    guarda o histórico e os cartões é o core-api."""
    learner = LearnerProfile(
        user_id="app",
        language=body.language,
        level=body.level,
        display_name=body.learner_name,
        interests=body.interests,
        interest_details=body.interest_details,
    )
    context = prompt_context(learner)

    correction = (await correction_agent.run(body.text, deps=context)).output
    history = to_model_messages([ChatLine(role=line.role, text=line.text) for line in body.history])
    reply = await tutor_agent.run(
        body.text,
        deps=context.model_copy(update={"had_mistakes": correction.has_mistakes}),
        message_history=history,
    )

    return TurnProposal(
        reply=reply.output,
        corrections=correction.mistakes,
        natural_version=correction.natural_version,
    )


@router.post("/tutor/call-corrections")
async def post_call_correction(body: CallCorrectionIn) -> CallCorrectionOut:
    """Fim da chamada ao vivo: uma correção só, com as falas do aluno juntas. O corretor
    devolve no máximo 3 erros, então saem os mais importantes da chamada."""
    learner = LearnerProfile(
        user_id="app",
        language=body.language,
        level=body.level,
        display_name=body.learner_name,
        interests=body.interests,
        interest_details=body.interest_details,
    )
    said = "\n".join(line[:2000] for line in body.lines)
    correction = (await correction_agent.run(said, deps=prompt_context(learner))).output

    return CallCorrectionOut(corrections=correction.mistakes)


@router.post("/tutor/transcriptions")
async def post_transcription(body: TranscriptionIn, stt: SttDep) -> TranscriptionOut:
    """Só transcreve; o core-api manda o texto para `/tutor/turns` em seguida."""
    try:
        audio = base64.b64decode(body.audio_b64, validate=True)
    except binascii.Error as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "invalid base64") from exc

    transcript = await stt.transcribe(audio, body.filename, body.language)
    if not transcript:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "no speech detected")

    return TranscriptionOut(transcript=transcript)


@router.post("/tutor/live-sessions")
async def post_live_session(body: LiveContext, http: HttpDep) -> LiveSession:
    """Abre uma chamada ao vivo: devolve a chave efêmera do Realtime com o tutor configurado."""
    learner = LearnerProfile(
        user_id="app",
        language=body.language,
        level=body.level,
        display_name=body.learner_name,
        interests=body.interests,
        interest_details=body.interest_details,
    )
    try:
        return await create_live_session(
            http, prompt_context(learner), body.language, body.safety_id
        )
    except RealtimeUnavailableError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "live mode unavailable") from exc


@router.post("/tutor/missions")
async def post_mission(body: MissionIn) -> Mission:
    """Missão do dia para o app, sem banco: o core-api guarda uma por dia e idioma."""
    learner = LearnerProfile(
        user_id="app",
        language=body.language,
        level=body.level,
        display_name=body.learner_name,
        interests=body.interests,
        interest_details=body.interest_details,
    )
    return (await mission_agent.run(deps=prompt_context(learner))).output


@router.post("/tutor/mnemonics")
async def post_mnemonic(body: MnemonicIn) -> Mnemonic:
    """Macete para um cartão teimoso do app, como o `leech_tip` do chat."""
    learner = LearnerProfile(user_id="app", language=body.language, level=body.level)
    context = prompt_context(learner).model_copy(
        update={"card_front": body.card_front, "card_back": body.card_back}
    )
    return (await mnemonic_agent.run(deps=context)).output


@router.post("/tutor/translations")
async def post_translation(body: TranslationIn) -> Translation:
    """Tradução de uma legenda do tutor, quando o aluno toca nela (não traduz tudo: custo)."""
    learner = LearnerProfile(user_id="app", language=body.language)
    return (await translation_agent.run(body.text, deps=prompt_context(learner))).output
