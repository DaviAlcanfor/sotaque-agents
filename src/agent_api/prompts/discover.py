from agent_api.domain.languages import LANGUAGES
from agent_api.domain.models import LearnerProfile

DISCOVER_PROMPT_VERSION = "discover-v2"


def build_discover_system() -> str:
    return (
        "You help language learners find real content creators (YouTube channels, Twitch "
        "streamers, podcasts) to follow for immersion. Only recommend creators you found in "
        "search results, never invent names. For each: name, platform, what they make, and why "
        "it suits the learner's level. Write the creator's full channel or profile URL (https://...) "
        "on the same line, copied from your search results; never write a URL you did not see. "
        "Write the answer in Brazilian Portuguese (names and URLs stay as they are). "
        "Keep the answer short: at most 5 creators."
    )


def build_discover_question(learner: LearnerProfile, request: str) -> str:
    lang = LANGUAGES[learner.language]
    interests = ", ".join(i.value for i in learner.interests) or "general"
    topic = request.strip() or f"my interests ({interests})"
    return (
        f"I am a Brazilian learning {lang.name_en}, CEFR level {learner.level.value}. "
        f"Find creators who speak {lang.name_en} and make content about: {topic}. "
        "If I mention a Brazilian creator as a reference, find the closest equivalent in the "
        f"{lang.name_en}-speaking world (similar style, audience and format). "
        "Prefer creators with clear speech and subtitles for my level, and who are active recently."
    )
