# Catálogo de prompts

| Prompt | Versão | Arquivo | Saída |
|---|---|---|---|
| Tutor (Sam, Camille, Lin ou Layla, por idioma) | `tutor-v2` | `prompts/tutor.py` | texto |
| Correção | `correction-v2` | `prompts/correction.py` | `CorrectionResult` |
| Onboarding | `onboarding-v3` | `prompts/onboarding.py` | `OnboardingStep` |
| Missão | `mission-v2` | `prompts/mission.py` | `Mission` |
| Revisão (juiz) | `review-v2` | `prompts/review.py` | `Verdict` |

Todos os prompts recebem o idioma do perfil e leem as regras de `domain/languages.py` (v2 = multi-idioma). Ao mudar um prompt, suba a versão e rode manualmente 5–10 frases típicas de A1 em cada idioma com o modelo real.
O log de cada turno registra as versões de tutor e correção, tokens e custo estimado.
