from __future__ import annotations

import re
from collections.abc import Mapping

from .model import Symbol


OBJECT_FORMAT = "citu-object-v1"
EXECUTABLE_FORMAT = "citu-executable-v1"

_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
_INDEX = rf"(?:-?\d+|{_NAME})"
_OPERAND = rf"(?:'[^']*'|-?\d+(?:\.\d+)?|{_NAME}(?:\[{_INDEX}\])?)"
_BINARY = re.compile(
    rf"(?P<left>{_OPERAND})\s+"
    r"(?P<operator>==|!=|<=|>=|[+\-*/%<>]|aur|ya)\s+"
    rf"(?P<right>{_OPERAND})\Z"
)
_UNARY = re.compile(
    rf"(?P<operator>NEG|NOT)\s+(?P<operand>{_OPERAND})\Z"
)
_ARRAY = re.compile(rf"(?P<name>{_NAME})\[(?P<index>{_INDEX})\]\Z")
_SCALAR = re.compile(_NAME + r"\Z")
_INTEGER = re.compile(r"-?\d+\Z")
_REAL = re.compile(r"-?\d+\.\d+\Z")


class CituExecutableError(Exception):
    """Raised when TAC cannot be represented by the executable format."""


class ExecutableGenerator:
    """Converts optimized TAC and semantic symbols into a relocatable object."""

    def generate(
        self, instructions: list[str], symbols: Mapping[str, Symbol]
    ) -> dict[str, object]:
        object_instructions: list[dict[str, object]] = []
        for line_number, instruction in enumerate(instructions, start=1):
            stripped = instruction.strip()
            if not stripped:
                continue
            if stripped.endswith(":"):
                label = stripped[:-1]
                if not _SCALAR.fullmatch(label):
                    raise CituExecutableError(
                        f"TAC line {line_number}: invalid label '{label}'"
                    )
                object_instructions.append({"op": "label", "name": label})
            elif stripped.startswith("goto "):
                object_instructions.append(
                    {"op": "jump", "target": stripped[len("goto "):].strip()}
                )
            elif stripped.startswith("ifFalse "):
                match = re.fullmatch(
                    rf"ifFalse\s+({_OPERAND})\s+goto\s+({_NAME})", stripped
                )
                if not match:
                    raise CituExecutableError(
                        f"TAC line {line_number}: invalid conditional jump"
                    )
                condition, target = match.groups()
                object_instructions.append(
                    {
                        "op": "jump_if_false",
                        "condition": self._expression(condition, line_number),
                        "target": target,
                    }
                )
            elif stripped.startswith("print "):
                object_instructions.append(
                    {
                        "op": "print",
                        "value": self._expression(stripped[len("print "):], line_number),
                    }
                )
            elif " = " in stripped:
                target, expression = stripped.split(" = ", 1)
                object_instructions.append(
                    {
                        "op": "assign",
                        "target": self._target(target, line_number),
                        "value": self._expression(expression, line_number),
                    }
                )
            else:
                raise CituExecutableError(
                    f"TAC line {line_number}: unsupported instruction '{stripped}'"
                )

        symbol_records = []
        for symbol in symbols.values():
            symbol_records.append(
                {
                    "name": symbol.name,
                    "data_type": symbol.data_type,
                    "kind": symbol.kind,
                    "array_size": symbol.array_size,
                }
            )
        return {
            "format": OBJECT_FORMAT,
            "symbols": symbol_records,
            "instructions": object_instructions,
        }

    def _target(self, target: str, line_number: int) -> dict[str, str]:
        array = _ARRAY.fullmatch(target)
        if array:
            return {
                "kind": "index",
                "name": array.group("name"),
                "index": array.group("index"),
            }
        if _SCALAR.fullmatch(target):
            return {"kind": "variable", "name": target}
        raise CituExecutableError(
            f"TAC line {line_number}: invalid assignment target '{target}'"
        )

    def _expression(self, expression: str, line_number: int) -> dict[str, object]:
        expression = expression.strip()
        binary = _BINARY.fullmatch(expression)
        if binary:
            left, operator, right = binary.groups()
            return {
                "kind": "binary",
                "operator": operator,
                "left": self._expression(left, line_number),
                "right": self._expression(right, line_number),
            }
        unary = _UNARY.fullmatch(expression)
        if unary:
            return {
                "kind": "unary",
                "operator": unary.group("operator"),
                "operand": self._expression(unary.group("operand"), line_number),
            }
        if _INTEGER.fullmatch(expression):
            return {"kind": "integer", "value": int(expression)}
        if _REAL.fullmatch(expression):
            return {"kind": "real", "value": float(expression)}
        if len(expression) >= 2 and expression[0] == "'" and expression[-1] == "'":
            return {"kind": "character", "value": expression[1:-1]}
        array = _ARRAY.fullmatch(expression)
        if array:
            return {
                "kind": "index",
                "name": array.group("name"),
                "index": array.group("index"),
            }
        if _SCALAR.fullmatch(expression):
            return {"kind": "variable", "name": expression}
        raise CituExecutableError(
            f"TAC line {line_number}: unsupported expression '{expression}'"
        )


def generate_object(
    instructions: list[str], symbols: Mapping[str, Symbol]
) -> dict[str, object]:
    return ExecutableGenerator().generate(instructions, symbols)
