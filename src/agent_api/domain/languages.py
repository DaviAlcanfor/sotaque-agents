from dataclasses import dataclass
from enum import StrEnum
from typing import Final


class Language(StrEnum):
    EN = "en"
    FR = "fr"
    ES = "es"
    IT = "it"
    ZH = "zh"
    AR = "ar"


class AlphabetKind(StrEnum):
    """DIFFERENT = escrita que o aluno precisa aprender do zero (ganha a trilha /alfabeto)."""

    LATIN = "latin"
    DIFFERENT = "different_alphabet"


@dataclass(frozen=True, slots=True)
class LanguageSpec:
    """Tudo que muda de um idioma para outro. Adicionar idioma = adicionar uma entrada aqui."""

    code: Language
    name_en: str  # usado nos prompts
    name_pt: str  # usado nas mensagens ao aluno
    flag: str
    tutor_name: str
    stt_code: str  # ISO 639-1 para o Whisper
    style_rule: str  # regra de escrita específica (escrita, romanização)
    dialogue_example: str  # exemplo do tutor (few-shot)
    correction_example: str  # exemplo do corretor (few-shot)
    alphabet: AlphabetKind = AlphabetKind.LATIN

    @property
    def label(self) -> str:
        return f"{self.flag} {self.name_pt}"


LANGUAGES: Final[dict[Language, LanguageSpec]] = {
    Language.EN: LanguageSpec(
        code=Language.EN,
        name_en="English",
        name_pt="Inglês",
        flag="🇬🇧",
        tutor_name="Sam",
        stt_code="en",
        style_rule="Use plain, everyday English.",
        dialogue_example="Learner: I like play games.\nSam: Cool! What game do you play the most?",
        correction_example=(
            'Input: "I go to school yesterday"\n'
            'Output: has_mistakes=true, mistakes=[{original: "I go", corrected: "I went", '
            "category: \"grammar\", explanation_pt: \"Para falar do passado, 'go' vira 'went'.\"}]"
        ),
    ),
    Language.FR: LanguageSpec(
        code=Language.FR,
        name_en="French",
        name_pt="Francês",
        flag="🇫🇷",
        tutor_name="Camille",
        stt_code="fr",
        style_rule=(
            "Use standard French with correct accents. Prefer informal 'tu' unless the learner "
            "uses 'vous'."
        ),
        dialogue_example=(
            "Learner: J'aime jouer jeux.\nCamille: Cool ! À quel jeu tu joues le plus ?"
        ),
        correction_example=(
            'Input: "Hier, je vais à l\'école"\n'
            'Output: has_mistakes=true, mistakes=[{original: "je vais", corrected: "je suis allé", '
            'category: "grammar", explanation_pt: "Para o passado, use o passé composé: '
            "'je suis allé'.\"}]"
        ),
    ),
    Language.ES: LanguageSpec(
        code=Language.ES,
        name_en="Spanish",
        name_pt="Espanhol",
        flag="🇪🇸",
        tutor_name="Lucía",
        stt_code="es",
        style_rule=(
            "Use neutral Latin American Spanish with correct accents and ¿? ¡! marks. "
            "When relevant, point out 'falsos amigos' and 'portunhol' traps (e.g. 'embarazada')."
        ),
        dialogue_example=(
            "Learner: Me gusta jugar videojuegos.\nLucía: ¡Qué bueno! ¿A qué juego juegas más?"
        ),
        correction_example=(
            'Input: "Ayer yo voy a la escuela"\n'
            'Output: has_mistakes=true, mistakes=[{original: "voy", corrected: "fui", '
            'category: "grammar", explanation_pt: "Para o passado, use o pretérito: '
            "'fui'.\"}]"
        ),
    ),
    Language.IT: LanguageSpec(
        code=Language.IT,
        name_en="Italian",
        name_pt="Italiano",
        flag="🇮🇹",
        tutor_name="Giulia",
        stt_code="it",
        style_rule=(
            "Use standard Italian with correct accents and double consonants. Prefer informal "
            "'tu'. When relevant, point out 'falsos amigos' with Portuguese."
        ),
        dialogue_example=(
            "Learner: Mi piace giocare ai videogiochi.\n"
            "Giulia: Che bello! A quale gioco giochi di più?"
        ),
        correction_example=(
            'Input: "Ieri io vado a scuola"\n'
            'Output: has_mistakes=true, mistakes=[{original: "vado", corrected: "sono andato", '
            'category: "grammar", explanation_pt: "Para o passado, use o passato prossimo: '
            "'sono andato'.\"}]"
        ),
    ),
    Language.ZH: LanguageSpec(
        code=Language.ZH,
        name_en="Mandarin Chinese",
        name_pt="Chinês (mandarim)",
        flag="🇨🇳",
        tutor_name="Lin",
        stt_code="zh",
        style_rule=(
            "Write in Simplified Chinese characters using HSK 1-2 vocabulary. After EVERY "
            "sentence add pinyin with tone marks in parentheses, e.g. 你好 (nǐ hǎo)."
        ),
        dialogue_example=(
            "Learner: 我喜欢玩游戏。\n"
            "Lin: 太好了！(Tài hǎo le!) 你最喜欢什么游戏？(Nǐ zuì xǐhuan shénme yóuxì?)"
        ),
        alphabet=AlphabetKind.DIFFERENT,
        correction_example=(
            'Input: "我有三书"\n'
            'Output: has_mistakes=true, mistakes=[{original: "三书", corrected: "三本书", '
            'category: "grammar", explanation_pt: "Em chinês, números pedem um classificador: '
            "'本' (běn) para livros.\"}]"
        ),
    ),
    Language.AR: LanguageSpec(
        code=Language.AR,
        name_en="Modern Standard Arabic",
        name_pt="Árabe (padrão moderno)",
        flag="🇸🇦",
        tutor_name="Layla",
        stt_code="ar",
        style_rule=(
            "Write in Modern Standard Arabic (Fusha) with Arabic script. After EVERY sentence "
            "add a simple Latin transliteration in parentheses. Keep vocabulary basic."
        ),
        dialogue_example=(
            "Learner: أنا أحب الألعاب.\n"
            "Layla: رائع! (Rāʾiʿ!) ما هي لعبتك المفضلة؟ (Mā hiya luʿbatuka al-mufaḍḍala?)"
        ),
        alphabet=AlphabetKind.DIFFERENT,
        correction_example=(
            'Input: "أنا ذهبت إلى المدرسة غدا"\n'
            'Output: has_mistakes=true, mistakes=[{original: "غدا", corrected: "أمس", '
            'category: "vocabulary", explanation_pt: "\'غدا\' significa amanhã; para ontem, '
            "use 'أمس' (ams).\"}]"
        ),
    ),
}

_ALIASES: Final[dict[Language, tuple[str, ...]]] = {
    Language.EN: ("en", "english", "ingles", "inglês", "ingles", "inglés"),
    Language.FR: ("fr", "french", "frances", "francês", "français", "francais"),
    Language.ES: ("es", "spanish", "espanhol", "espanol", "español", "castelhano"),
    Language.IT: ("it", "italian", "italiano", "italien"),
    Language.ZH: ("zh", "chinese", "chines", "chinês", "mandarim", "mandarin", "中文"),
    Language.AR: ("ar", "arabic", "arabe", "árabe", "العربية"),
}

SWITCH_HINT: Final = "Para trocar depois, use /idioma."


def resolve_language(text: str) -> Language | None:
    """Reconhece o idioma por nome ou código ('fr', 'francês', 'chinese'...)."""
    needle = text.strip().lower().lstrip("/")
    for language, aliases in _ALIASES.items():
        if needle in aliases:
            return language

    return None


def language_menu() -> str:
    options = "\n".join(
        f"• {spec.label}  →  /idioma {spec.code.value}" for spec in LANGUAGES.values()
    )

    return f"Qual idioma você quer praticar? 🌍\n\n{options}"
