import re
import unicodedata
from dataclasses import dataclass
from typing import Final

from agent_api.domain.languages import LANGUAGES, AlphabetKind, Language

LESSON_BATCH: Final = 3  # símbolos por lição


@dataclass(frozen=True, slots=True)
class AlphabetItem:
    symbol: str
    name: str  # ar: nome da letra; zh: pinyin com tons
    hint_pt: str  # som (ar) ou significado (zh), em português
    answers: tuple[str, ...]  # respostas aceitas (comparadas sem acento/pontuação)
    example: str = ""  # só árabe: palavra de exemplo

    @property
    def back(self) -> str:
        """Resposta mostrada quando o aluno erra."""
        return f"{self.symbol} = {self.name}"


def _ar(symbol: str, name: str, hint_pt: str, example: str, *answers: str) -> AlphabetItem:
    return AlphabetItem(symbol, name, hint_pt, (name, *answers), example)


def _zh(symbol: str, pinyin: str, meaning_pt: str, *answers: str) -> AlphabetItem:
    return AlphabetItem(symbol, pinyin, meaning_pt, (pinyin, meaning_pt, *answers))


# 28 letras, na ordem tradicional. Respostas: nome, som e variantes comuns de transliteração.
ARABIC_LETTERS: Final = (
    _ar("ا", "alif", "vogal 'a' longa (como em 'pá')", "أب (ab) = pai", "alef", "a"),
    _ar("ب", "bā", "som de 'b' (bola)", "بيت (bayt) = casa", "ba", "baa", "b"),
    _ar("ت", "tā", "som de 't' (tato)", "تفاح (tuffāḥ) = maçã", "ta", "taa", "t"),
    _ar(
        "ث",
        "thā",
        "'th' do inglês 'think' (língua entre os dentes)",
        "ثلج (thalj) = gelo",
        "tha",
        "th",
    ),
    _ar(
        "ج",
        "jīm",
        "som de 'dj' (como 'j' do inglês 'jam')",
        "جمل (jamal) = camelo",
        "jim",
        "jeem",
        "j",
    ),
    _ar(
        "ح",
        "ḥā",
        "'h' forte e soprado, vindo do fundo da garganta",
        "حليب (ḥalīb) = leite",
        "ha",
        "h",
    ),
    _ar(
        "خ", "khā", "'kh': como o 'rr' forte do carioca ('carro')", "خبز (khubz) = pão", "kha", "kh"
    ),
    _ar("د", "dāl", "som de 'd' (dado)", "دب (dubb) = urso", "dal", "daal", "d"),
    _ar(
        "ذ",
        "dhāl",
        "'th' do inglês 'this' (língua entre os dentes)",
        "ذرة (dhura) = milho",
        "dhal",
        "thal",
        "dh",
    ),
    _ar("ر", "rā", "'r' vibrante, como em 'caro'", "رجل (rajul) = homem", "ra", "raa", "r"),
    _ar("ز", "zāy", "som de 'z' (zebra)", "زهرة (zahra) = flor", "zay", "zayn", "zain", "z"),
    _ar("س", "sīn", "som de 's' (sapo)", "سمك (samak) = peixe", "sin", "seen", "s"),
    _ar("ش", "shīn", "som de 'ch' (chá)", "شمس (shams) = sol", "shin", "sheen", "sh"),
    _ar(
        "ص",
        "ṣād",
        "'s' enfático (mais grosso, boca mais para trás)",
        "صباح (ṣabāḥ) = manhã",
        "sad",
        "saad",
        "s",
    ),
    _ar("ض", "ḍād", "'d' enfático (mais grosso)", "ضوء (ḍawʾ) = luz", "dad", "daad", "d"),
    _ar("ط", "ṭā", "'t' enfático (mais grosso)", "طالب (ṭālib) = estudante", "ta", "taa", "t"),
    _ar("ظ", "ẓā", "'dh' enfático (mais grosso)", "ظل (ẓill) = sombra", "za", "dha", "z"),
    _ar(
        "ع",
        "ʿayn",
        "som gutural: a garganta se aperta, sem equivalente em português",
        "عين (ʿayn) = olho",
        "ayn",
        "ain",
        "ayin",
    ),
    _ar(
        "غ",
        "ghayn",
        "'gh': como o 'r' do francês, gargarejado",
        "غابة (ghāba) = floresta",
        "ghain",
        "gh",
    ),
    _ar("ف", "fā", "som de 'f' (faca)", "فيل (fīl) = elefante", "fa", "faa", "f"),
    _ar(
        "ق",
        "qāf",
        "'q': um 'k' bem lá no fundo da garganta",
        "قمر (qamar) = lua",
        "qaf",
        "qaaf",
        "q",
    ),
    _ar("ك", "kāf", "som de 'k' (casa)", "كتاب (kitāb) = livro", "kaf", "kaaf", "k"),
    _ar("ل", "lām", "som de 'l' (lua)", "ليمون (laymūn) = limão", "lam", "laam", "l"),
    _ar("م", "mīm", "som de 'm' (mala)", "ماء (māʾ) = água", "mim", "meem", "m"),
    _ar("ن", "nūn", "som de 'n' (nada)", "نجم (najm) = estrela", "nun", "noon", "n"),
    _ar("ه", "hā", "'h' suave, como em inglês 'hello'", "هلال (hilāl) = lua crescente", "ha", "h"),
    _ar(
        "و",
        "wāw",
        "'w' (como em 'water') ou vogal 'u' longa",
        "وردة (warda) = rosa",
        "waw",
        "w",
        "u",
    ),
    _ar(
        "ي", "yā", "'y' (como em 'yes') ou vogal 'i' longa", "يد (yad) = mão", "ya", "yaa", "y", "i"
    ),
)

# 24 caracteres do HSK 1, dos mais simples aos mais complexos em traços.
CHINESE_CHARACTERS: Final = (
    _zh("一", "yī", "um"),
    _zh("二", "èr", "dois"),
    _zh("三", "sān", "três"),
    _zh("十", "shí", "dez"),
    _zh("人", "rén", "pessoa"),
    _zh("大", "dà", "grande"),
    _zh("小", "xiǎo", "pequeno"),
    _zh("口", "kǒu", "boca"),
    _zh("日", "rì", "sol", "dia"),
    _zh("月", "yuè", "lua", "mês", "mes"),
    _zh("山", "shān", "montanha"),
    _zh("水", "shuǐ", "água", "agua"),
    _zh("火", "huǒ", "fogo"),
    _zh("木", "mù", "árvore", "madeira", "arvore"),
    _zh("土", "tǔ", "terra"),
    _zh("女", "nǚ", "mulher", "nv"),
    _zh("子", "zǐ", "filho", "criança", "crianca"),
    _zh("我", "wǒ", "eu"),
    _zh("你", "nǐ", "você", "voce", "tu"),
    _zh("他", "tā", "ele"),
    _zh("好", "hǎo", "bom", "bem"),
    _zh("学", "xué", "estudar", "aprender"),
    _zh("中", "zhōng", "meio", "centro", "China"),
    _zh("爱", "ài", "amor", "amar"),
)

_CURRICULA: Final[dict[Language, tuple[AlphabetItem, ...]]] = {
    Language.AR: ARABIC_LETTERS,
    Language.ZH: CHINESE_CHARACTERS,
}

_INTRO_PT: Final[dict[Language, str]] = {
    Language.AR: (
        "🔤 *Alfabeto árabe*\n"
        "• Escreve-se da *direita para a esquerda*.\n"
        "• São 28 letras. Quase todas se ligam às vizinhas e mudam de forma: "
        "*isolada, inicial, medial e final*.\n"
        "• As vogais curtas (a, i, u) normalmente não são escritas.\n\n"
        "Vou mostrar 3 letras por vez, com a imagem das 4 formas."
    ),
    Language.ZH: (
        "🔤 *Escrita chinesa*\n"
        "• Não existe alfabeto: cada *caractere* (汉字) representa uma palavra ou ideia.\n"
        "• O *pinyin* é a leitura em letras latinas, com *tons* (mā má mǎ mà).\n"
        "• Regras dos traços: de cima para baixo, da esquerda para a direita; "
        "horizontal antes da vertical que a cruza; fechar a 'caixa' por último.\n\n"
        "Vou mostrar 3 caracteres por vez, com a ordem dos traços numerada."
    ),
}

_QUESTION_PT: Final[dict[Language, str]] = {
    Language.AR: "Que letra é esta? Escreva o nome ou o som.",
    Language.ZH: "Que caractere é este? Escreva o pinyin ou o significado.",
}


def has_alphabet_track(language: Language) -> bool:
    return LANGUAGES[language].alphabet is AlphabetKind.DIFFERENT


def curriculum(language: Language) -> tuple[AlphabetItem, ...]:
    return _CURRICULA.get(language, ())


def intro_pt(language: Language) -> str:
    return _INTRO_PT[language]


def question_front(language: Language, item: AlphabetItem) -> str:
    return f"🔤 {item.symbol}\n{_QUESTION_PT[language]}"


def find_item(language: Language, symbol: str) -> AlphabetItem | None:
    return next((i for i in curriculum(language) if i.symbol == symbol), None)


def lesson_caption(language: Language, item: AlphabetItem) -> str:
    """Legenda da imagem na lição (a resposta aparece aqui, não na revisão)."""
    if language is Language.AR:
        return (
            f"{item.symbol}  {item.name}\n"
            f"Som: {item.hint_pt}\n"
            f"Formas (da esquerda p/ direita): isolada · inicial · medial · final\n"
            f"Exemplo: {item.example}"
        )

    return (
        f"{item.symbol}  {item.name}\n"
        f"Significado: {item.hint_pt}\n"
        "Siga a ordem dos números para escrever."
    )


_STRIP: Final = re.compile(r"[^a-z]")


def _normalize(text: str) -> str:
    """Sem acento, tom, apóstrofo ou espaço: 'Hǎo', 'hao3' e 'HAO' viram 'hao'."""
    decomposed = unicodedata.normalize("NFD", text.lower())

    return _STRIP.sub("", "".join(c for c in decomposed if not unicodedata.combining(c)))


def check_answer(language: Language, symbol: str, answer: str) -> bool:
    item = find_item(language, symbol)
    if item is None:
        return False

    given = _normalize(answer)

    return bool(given) and given in {_normalize(a) for a in item.answers}
