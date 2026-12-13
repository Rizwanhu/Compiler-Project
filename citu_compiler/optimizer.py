from __future__ import annotations

import re
from collections.abc import Iterable


_TOKEN = re.compile(r"'[^']*'|[A-Za-z_][A-Za-z0-9_]*")
_INTEGER = re.compile(r"-?\d+\Z")
_REAL = re.compile(r"-?\d+\.\d+\Z")
_TEMPORARY = re.compile(r"t\d+\Z")
_BINARY = re.compile(
    r"(?P<left>-?\d+|[A-Za-z_][A-Za-z0-9_]*)\s+"
    r"(?P<operator>==|!=|<=|>=|[+\-*/%<>]|aur|ya)\s+"
    r"(?P<right>-?\d+|[A-Za-z_][A-Za-z0-9_]*)\Z"
)


class TACOptimizer:
    """Applies safe, local simplifications to generated three-address code."""

    def __init__(self, variable_names: Iterable[str] = ()):
        self.variable_names = frozenset(variable_names)

    def optimize(self, instructions: list[str]) -> list[str]:
        optimized: list[str] = []
        aliases: dict[str, str] = {}

        for instruction in instructions:
            stripped = instruction.strip()
            if not stripped:
                continue
            if stripped.endswith(":") or stripped.startswith(("goto ", "ifFalse ")):
                self._materialize_aliases(aliases, optimized)
                optimized.append(instruction)
                continue
            if stripped.startswith("print "):
                expression = self._resolve(stripped[len("print "):], aliases)
                optimized.append(f"    print {expression}")
                continue

            separator = " = "
            if separator not in stripped:
                self._materialize_aliases(aliases, optimized)
                optimized.append(instruction)
                continue

            target, expression = stripped.split(separator, 1)
            expression = self._simplify(self._resolve(expression, aliases))
            if self._is_temporary(target):
                self._materialize_dependents(target, aliases, optimized)
                aliases.pop(target, None)
                if self._is_copy_source(expression):
                    if expression != target:
                        aliases[target] = expression
                    continue
            elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", target):
                if expression == target:
                    continue
                self._materialize_dependents(target, aliases, optimized)

            target = self._resolve(target, aliases)
            optimized.append(f"    {target} = {expression}")

        return optimized

    def _is_temporary(self, name: str) -> bool:
        return bool(_TEMPORARY.fullmatch(name)) and name not in self.variable_names

    def _is_copy_source(self, expression: str) -> bool:
        if _INTEGER.fullmatch(expression) or _REAL.fullmatch(expression):
            return True
        if len(expression) >= 2 and expression[0] == "'" and expression[-1] == "'":
            return True
        return bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", expression))

    @staticmethod
    def _resolve(expression: str, aliases: dict[str, str]) -> str:
        return _TOKEN.sub(
            lambda match: match.group(0)
            if match.group(0).startswith("'")
            else aliases.get(match.group(0), match.group(0)),
            expression,
        )

    def _materialize_dependents(
        self,
        name: str,
        aliases: dict[str, str],
        output: list[str],
    ) -> None:
        dependents = [alias for alias, value in aliases.items() if value == name]
        for alias in dependents:
            output.append(f"    {alias} = {name}")
            aliases.pop(alias)

    @staticmethod
    def _materialize_aliases(aliases: dict[str, str], output: list[str]) -> None:
        for alias, value in aliases.items():
            output.append(f"    {alias} = {value}")
        aliases.clear()

    @staticmethod
    def _simplify(expression: str) -> str:
        unary = re.fullmatch(r"(NEG|NOT)\s+(-?\d+)", expression)
        if unary:
            operator, raw_value = unary.groups()
            value = int(raw_value)
            if operator == "NOT":
                return "0" if value != 0 else "1"
            negated = -value
            if -(2**31) <= negated <= 2**31 - 1:
                return str(negated)
            return expression

        binary = _BINARY.fullmatch(expression)
        if not binary:
            return expression
        left, operator, right = binary.groups()

        if _INTEGER.fullmatch(left) and _INTEGER.fullmatch(right):
            folded = TACOptimizer._fold_integer(int(left), operator, int(right))
            if folded is not None:
                return str(folded)

        if operator == "+":
            if right == "0":
                return left
            if left == "0":
                return right
        elif operator == "-" and right == "0":
            return left
        elif operator == "*" and (left == "1" or right == "1"):
            return right if left == "1" else left
        elif operator == "/" and right == "1":
            return left
        return expression

    @staticmethod
    def _fold_integer(left: int, operator: str, right: int) -> int | None:
        if operator in ("+", "-", "*", "/", "%"):
            if operator == "+":
                result = left + right
            elif operator == "-":
                result = left - right
            elif operator == "*":
                result = left * right
            else:
                if right == 0:
                    return None
                quotient = abs(left) // abs(right)
                if (left < 0) != (right < 0):
                    quotient = -quotient
                result = quotient if operator == "/" else left - quotient * right
            if -(2**31) <= result <= 2**31 - 1:
                return result
            return None

        comparisons = {
            "==": left == right,
            "!=": left != right,
            "<": left < right,
            ">": left > right,
            "<=": left <= right,
            ">=": left >= right,
            "aur": left != 0 and right != 0,
            "ya": left != 0 or right != 0,
        }
        if operator in comparisons:
            return int(comparisons[operator])
        return None


def optimize_tac(
    instructions: list[str],
    variable_names: Iterable[str] = (),
) -> list[str]:
    return TACOptimizer(variable_names).optimize(instructions)
