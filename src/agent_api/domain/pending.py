from pydantic import BaseModel


class QuizState(BaseModel):
    """Sessão de quiz em andamento."""

    card_id: int
    correct: str  # letra certa, A-D
    answer: str  # texto certo, para o feedback
    left: int  # perguntas restantes, contando esta
    score: int


class ExamPending(BaseModel):
    section: str
    task: str  # enunciado mostrado ao aluno, para o corretor ter o contexto


class Pending(BaseModel):
    """Modo de prática que espera a próxima mensagem. Só um por vez: o padrão é nenhum."""

    card_id: int | None = None
    quiz: QuizState | None = None
    exam: ExamPending | None = None


class ChatLine(BaseModel):
    """Uma fala do histórico (texto puro: o modelo só precisa do que foi dito)."""

    role: str  # "user" | "assistant"
    text: str
