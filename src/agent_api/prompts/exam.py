from agent_api.domain.exams import Exam, ExamSection
from agent_api.domain.languages import LANGUAGES
from agent_api.domain.levels import LEVEL_GUIDANCE
from agent_api.domain.models import LearnerProfile
from agent_api.prompts.builder import PromptSpec

EXAM_PROMPT_VERSION = "exam-v1"

_SECTION_RULES: dict[ExamSection, str] = {
    "writing": "A written production task (message, email, short text). material = the task statement.",
    "speaking": "A spoken production task the learner will answer with a voice note of 30-60 seconds. material = the question or situation.",
    "reading": "A short passage (60-120 words at A1-A2, up to 200 at B1-B2) in the target language, then 3 comprehension questions. material = the passage; questions = the 3 questions.",
    "vocabulary": "5 short fill-in-the-blank or sentence-making items for the level. material = a one-line instruction; questions = the 5 items.",
}


def build_exam_task_prompt(learner: LearnerProfile, exam: Exam, section: ExamSection) -> str:
    lang = LANGUAGES[learner.language]
    return PromptSpec(
        role=f"You write practice tasks in the style of the {exam.name} for a Brazilian learner.",
        context=(
            f"Target language: {lang.name_en}\n"
            f"Learner level: {learner.level.value} ({LEVEL_GUIDANCE[learner.level]})\n"
            f"Exam style: {exam.style_hint}\n"
            f"Interests (use for topics when natural): {', '.join(i.value for i in learner.interests) or 'general'}"
        ),
        rules=[
            _SECTION_RULES[section],
            f"material and questions are written in {lang.name_en}, at the learner's level.",
            "instructions_pt: one or two sentences in Brazilian Portuguese saying what to do and how to answer.",
            "It is practice in the STYLE of the exam, not an official item: do not claim official format, timing or scoring.",
        ],
        output_format="Return the structured object ExamTask. No extra text.",
    ).render()


def build_exam_grade_prompt(learner: LearnerProfile, exam: Exam, section: ExamSection) -> str:
    lang = LANGUAGES[learner.language]
    return PromptSpec(
        role=f"You give rubric-based feedback on a {exam.name}-style {section} answer for a Brazilian learner.",
        context=f"Target language: {lang.name_en}\nLearner level: {learner.level.value}",
        rules=[
            "Score each criterion 0-5: task_fulfilment, coherence, vocabulary, grammar.",
            "Judge against the learner's level, not against a native speaker.",
            "For spoken answers the text is an automatic transcript: ignore punctuation and do not judge pronunciation.",
            "strengths_pt and improvements_pt: at most 3 short items each, in Brazilian Portuguese, concrete.",
            f"improved_version: a better version of the answer, in {lang.name_en}, at the learner's level.",
            "These scores are an estimate for practice, not an official score.",
        ],
        output_format="Return the structured object ExamFeedback. No extra text.",
    ).render()
