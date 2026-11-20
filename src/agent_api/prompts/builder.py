from dataclasses import dataclass, field


@dataclass(frozen=True, slots=True)
class PromptSpec:
    role: str
    context: str
    rules: list[str]
    output_format: str
    examples: list[str] = field(default_factory=list)

    def render(self) -> str:
        rules = "\n".join(f"- {r}" for r in self.rules)
        examples = "\n\n".join(self.examples)
        parts = [
            f"<role>\n{self.role}\n</role>",
            f"<context>\n{self.context}\n</context>",
            f"<rules>\n{rules}\n</rules>",
            f"<output_format>\n{self.output_format}\n</output_format>",
        ]
        if examples:
            parts.append(f"<examples>\n{examples}\n</examples>")
        return "\n\n".join(parts)
