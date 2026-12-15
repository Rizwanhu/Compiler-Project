from __future__ import annotations

from collections.abc import Callable, Mapping

from .executable import EXECUTABLE_FORMAT


class CituExecutionError(Exception):
    """Raised when a linked Citu program fails during execution."""


class VirtualMachine:
    """Executes the portable linked executable format produced by the linker."""

    def run(
        self,
        executable: Mapping[str, object],
        write: Callable[[str], None] = print,
    ) -> None:
        if not isinstance(executable, Mapping):
            raise CituExecutionError("executable is not a JSON object")
        if executable.get("format") != EXECUTABLE_FORMAT:
            raise CituExecutionError("unsupported executable format")
        symbols = executable.get("symbols")
        instructions = executable.get("instructions")
        if not isinstance(symbols, list) or not isinstance(instructions, list):
            raise CituExecutionError("executable is missing symbols or instructions")

        values: dict[str, object] = {}
        for symbol in symbols:
            if not isinstance(symbol, dict):
                raise CituExecutionError("executable contains an invalid symbol")
            name, kind = symbol.get("name"), symbol.get("kind")
            if not isinstance(name, str) or name in values:
                raise CituExecutionError("executable contains a duplicate or invalid symbol")
            if kind == "array":
                size = symbol.get("array_size")
                if not isinstance(size, int) or size <= 0:
                    raise CituExecutionError(f"array '{name}' has an invalid size")
                values[name] = [0] * size
            elif kind == "scalar":
                values[name] = 0.0 if symbol.get("data_type") == "real" else 0
            else:
                raise CituExecutionError(f"symbol '{name}' has an invalid kind")

        pc = 0
        steps = 0
        while pc < len(instructions):
            steps += 1
            if steps > 10_000_000:
                raise CituExecutionError("execution step limit exceeded")
            instruction = instructions[pc]
            if not isinstance(instruction, dict):
                raise CituExecutionError(f"instruction {pc} is invalid")
            op = instruction.get("op")
            if op == "assign":
                target = instruction.get("target")
                result = self._evaluate(instruction.get("value"), values)
                self._assign(target, result, values)
            elif op == "print":
                write(str(self._evaluate(instruction.get("value"), values)))
            elif op == "jump":
                pc = self._jump_target(instruction.get("target"), len(instructions), pc)
                continue
            elif op == "jump_if_false":
                condition = self._evaluate(instruction.get("condition"), values)
                if not condition:
                    pc = self._jump_target(
                        instruction.get("target"), len(instructions), pc
                    )
                    continue
            else:
                raise CituExecutionError(
                    f"instruction {pc} has unsupported operation '{op}'"
                )
            pc += 1

    @staticmethod
    def _jump_target(target: object, instruction_count: int, pc: int) -> int:
        if (
            not isinstance(target, int)
            or isinstance(target, bool)
            or target < 0
            or target > instruction_count
        ):
            raise CituExecutionError(f"instruction {pc} has an invalid jump target")
        return target

    def _assign(
        self, target: object, value: object, variables: dict[str, object]
    ) -> None:
        if not isinstance(target, dict):
            raise CituExecutionError("assignment has an invalid target")
        kind = target.get("kind")
        name = target.get("name")
        if not isinstance(name, str):
            raise CituExecutionError("assignment target has an invalid name")
        if kind == "variable":
            variables[name] = value
            return
        if kind == "index":
            array = variables.get(name)
            if not isinstance(array, list):
                raise CituExecutionError(f"'{name}' is not an array")
            index = self._index(target.get("index"), variables, name)
            if index < 0 or index >= len(array):
                raise CituExecutionError(
                    f"array index {index} is out of bounds for '{name}'"
                )
            array[index] = value
            return
        raise CituExecutionError("assignment has an unsupported target")

    def _evaluate(self, expression: object, variables: dict[str, object]) -> object:
        if not isinstance(expression, dict):
            raise CituExecutionError("executable contains an invalid expression")
        kind = expression.get("kind")
        if kind in ("integer", "real", "character"):
            return expression.get("value")
        if kind == "variable":
            name = expression.get("name")
            if not isinstance(name, str) or name not in variables:
                raise CituExecutionError(f"variable '{name}' has no value")
            return variables[name]
        if kind == "index":
            name = expression.get("name")
            if not isinstance(name, str):
                raise CituExecutionError("array reference has an invalid name")
            array = variables.get(name)
            if not isinstance(array, list):
                raise CituExecutionError(f"'{name}' is not an array")
            index = self._index(expression.get("index"), variables, name)
            if index < 0 or index >= len(array):
                raise CituExecutionError(
                    f"array index {index} is out of bounds for '{name}'"
                )
            return array[index]
        if kind == "unary":
            operand = self._evaluate(expression.get("operand"), variables)
            operator = expression.get("operator")
            if operator == "NEG":
                return -operand
            if operator == "NOT":
                return int(not operand)
            raise CituExecutionError(f"unsupported unary operator '{operator}'")
        if kind == "binary":
            left = self._evaluate(expression.get("left"), variables)
            right = self._evaluate(expression.get("right"), variables)
            operator = expression.get("operator")
            try:
                return self._binary(operator, left, right)
            except (TypeError, OverflowError) as error:
                raise CituExecutionError(
                    f"invalid operands for operator '{operator}'"
                ) from error
        raise CituExecutionError(f"unsupported expression kind '{kind}'")

    @staticmethod
    def _index(index: object, variables: dict[str, object], array_name: str) -> int:
        if isinstance(index, int) and not isinstance(index, bool):
            return index
        if isinstance(index, str):
            try:
                return int(index)
            except ValueError:
                pass
            value = variables.get(index)
            if isinstance(value, int) and not isinstance(value, bool):
                return value
        raise CituExecutionError(f"index for '{array_name}' must be an integer")

    @staticmethod
    def _binary(operator: object, left: object, right: object) -> object:
        if operator == "+":
            return left + right
        if operator == "-":
            return left - right
        if operator == "*":
            return left * right
        if operator == "/":
            if right == 0:
                raise CituExecutionError("division by zero")
            if isinstance(left, float) or isinstance(right, float):
                return left / right
            quotient = abs(left) // abs(right)
            return -quotient if (left < 0) != (right < 0) else quotient
        if operator == "%":
            if right == 0:
                raise CituExecutionError("remainder by zero")
            quotient = abs(left) // abs(right)
            if (left < 0) != (right < 0):
                quotient = -quotient
            return left - quotient * right
        if operator == "==":
            return int(left == right)
        if operator == "!=":
            return int(left != right)
        if operator == "<":
            return int(left < right)
        if operator == ">":
            return int(left > right)
        if operator == "<=":
            return int(left <= right)
        if operator == ">=":
            return int(left >= right)
        if operator == "aur":
            return int(bool(left) and bool(right))
        if operator == "ya":
            return int(bool(left) or bool(right))
        raise CituExecutionError(f"unsupported binary operator '{operator}'")


def execute(
    executable: Mapping[str, object], write: Callable[[str], None] = print
) -> None:
    VirtualMachine().run(executable, write)
