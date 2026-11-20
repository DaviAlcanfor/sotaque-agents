# Catálogo de prompts

| Prompt | Versão | Arquivo | Saída |
|---|---|---|---|
| Tutor (Sam) | `tutor-v1` | `prompts/tutor.py` | texto |
| Correção | `correction-v1` | `prompts/correction.py` | `CorrectionResult` |
| Onboarding | `onboarding-v1` | `prompts/onboarding.py` | `OnboardingStep` |
| Missão | `mission-v1` | `prompts/mission.py` | `Mission` |
| Revisão (juiz) | `review-v1` | `prompts/review.py` | `Verdict` |

Ao mudar um prompt, suba a versão e rode manualmente 5–10 frases típicas de A1 com o modelo real.
O log de cada turno registra as versões de tutor e correção, tokens e custo estimado.
