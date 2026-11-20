# Catálogo de prompts

| Prompt | Versão | Arquivo | Saída |
|---|---|---|---|
| Tutor (Sam, Camille, Lin ou Layla, por idioma) | `tutor-v3` | `prompts/tutor.py` | texto |
| Correção | `correction-v3` | `prompts/correction.py` | `CorrectionResult` |
| Onboarding | `onboarding-v5` | `prompts/onboarding.py` | `OnboardingStep` |
| Missão | `mission-v3` | `prompts/mission.py` | `Mission` |
| Macete (palavra-chave) | `memory-v1` | `prompts/memory.py` | `Mnemonic` |
| Simulado: tarefa e correção | `exam-v1` | `prompts/exam.py` | `ExamTask`, `ExamFeedback` |
| Descoberta de criadores | `discover-v2` | `prompts/discover.py` | texto + fontes (Sonar) |
| Revisão (juiz) | `review-v2` | `prompts/review.py` | `Verdict` |

Todos os prompts recebem o idioma do perfil e leem as regras de `domain/languages.py` (v2 = multi-idioma). Ao mudar um prompt, suba a versão e rode manualmente 5–10 frases típicas de A1 em cada idioma com o modelo real.
O log de cada turno registra as versões de tutor e correção, tokens e custo estimado.
