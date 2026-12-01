# Catálogo de prompts

Cada agente é um arquivo em `services/agent-api/src/agent_api/prompts/`, carregado por `llm/agents.py`.

| Agente | Versão | Arquivo | Saída |
|---|---|---|---|
| Tutor (Sam, Camille, Lin ou Layla, por idioma) | `tutor-v4` | `tutor.yaml` | texto |
| Correção | `correction-v4` | `correction.yaml` | `CorrectionResult` |
| Onboarding | `onboarding-v6` | `onboarding.yaml` | `OnboardingStep` |
| Missão | `mission-v4` | `mission.yaml` | `Mission` |
| Macete (palavra-chave) | `memory-v2` | `mnemonic.yaml` | `Mnemonic` |
| Simulado: tarefa | `exam-task-v2` | `exam_task.yaml` | `ExamTask` |
| Simulado: correção | `exam-grade-v2` | `exam_grade.yaml` | `ExamFeedback` |
| Descoberta de criadores | `discover-v3` | `creators.yaml` (capability `WebSearch`) | texto com URLs |
| Revisão (juiz) | `review-v3` | `review.yaml` | `Verdict` |

As instruções são templates Handlebars (`{{language}}`, `{{#if interests}}…{{/if}}`) preenchidos pelo
`PromptContext` (`prompts/context.py`); o Pydantic AI valida, ao carregar o YAML, que toda variável existe.
As regras por idioma continuam em `domain/languages.py`. Ao mudar um prompt, suba `metadata.version` e rode
manualmente 5–10 frases típicas de A1 em cada idioma com o modelo real.
O log de cada turno registra as versões de tutor e correção, tokens e custo estimado.
