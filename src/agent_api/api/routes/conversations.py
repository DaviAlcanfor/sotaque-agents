from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from agent_api.api.deps import RepositoryDep, SttDep, TurnDepsDep, require_internal_key
from agent_api.api.turn import run_turn
from agent_api.audio.stt import MAX_AUDIO_BYTES, AudioTooLargeError
from agent_api.domain.languages import language_menu
from agent_api.schemas.conversation import AgentReply, MessageIn

router = APIRouter(tags=["conversations"], dependencies=[Depends(require_internal_key)])


@router.post("/conversations/{user_id}/messages")
async def post_message(user_id: str, body: MessageIn, deps: TurnDepsDep) -> AgentReply:
    return await run_turn(user_id, body.text, deps)


@router.post("/conversations/{user_id}/audio")
async def post_audio(
    user_id: str, file: UploadFile, deps: TurnDepsDep, stt: SttDep, repository: RepositoryDep
) -> AgentReply:
    language = await repository.get_active_language(user_id)
    if language is None:  # sem idioma não dá para transcrever: pede para escolher primeiro
        return AgentReply(text=language_menu())

    # Lê no máximo o limite + 1 byte: arquivo grande é recusado sem ir inteiro para a memória.
    audio = await file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "Áudio grande demais")

    try:
        transcript = await stt.transcribe(audio, file.filename or "audio.ogg", language)
    except AudioTooLargeError as exc:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, str(exc)) from exc

    if not transcript:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "no speech detected")

    reply = await run_turn(user_id, transcript, deps)

    return reply.model_copy(update={"transcript": transcript})
