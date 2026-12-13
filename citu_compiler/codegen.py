from __future__ import annotations

from dataclasses import dataclass, field

from .model import ASTNode, NodeKind


class CituCodeGenerationError(Exception):
    def __init__(self, line: int, message: str):
        super().__init__(f"{line}: code generation error: {message}")
        self.line = line
        self.message = message


@dataclass
class CodeGenerator:
    instructions: list[str] = field(default_factory=list)
    _next_temporary: int = 1
    _next_label: int = 1
    _loop_exit_labels: list[str] = field(default_factory=list)
    _source_names: set[str] = field(default_factory=set)

    def generate(self, program: ASTNode) -> list[str]:
        if program.kind != NodeKind.PROGRAM:
            raise ValueError("code generation requires a Program AST node")
        self.instructions = []
        self._next_temporary = 1
        self._next_label = 1
        self._loop_exit_labels = []
        self._source_names = self._declared_names(program)
        for node in program.children:
            self._statement(node)
        return list(self.instructions)

    def _temporary(self) -> str:
        while True:
            name = f"t{self._next_temporary}"
            self._next_temporary += 1
            if name not in self._source_names:
                return name

    @staticmethod
    def _declared_names(program: ASTNode) -> set[str]:
        names: set[str] = set()
        pending = [program]
        while pending:
            node = pending.pop()
            if node.kind == NodeKind.VAR_DECL:
                names.add(node.text.split("[", 1)[0])
            pending.extend(node.children)
        return names

    def _label(self) -> str:
        name = f"L{self._next_label}"
        self._next_label += 1
        return name

    def _emit(self, instruction: str) -> None:
        self.instructions.append(f"    {instruction}")

    def _statement(self, node: ASTNode) -> None:
        if node.kind == NodeKind.VAR_DECL:
            if node.children:
                self._emit(f"{node.text} = {self._expression(node.children[0])}")
        elif node.kind == NodeKind.ASSIGN:
            target, value = node.children
            result = self._expression(value)
            if target.kind == NodeKind.INDEX:
                index = self._expression(target.children[0])
                self._emit(f"{target.text}[{index}] = {result}")
            else:
                self._emit(f"{target.text} = {result}")
        elif node.kind == NodeKind.IF:
            condition, then_block = node.children[:2]
            else_label = self._label()
            end_label = self._label() if len(node.children) == 3 else None
            self._emit(f"ifFalse {self._expression(condition)} goto {else_label}")
            self._statement(then_block)
            if end_label is not None:
                self._emit(f"goto {end_label}")
            self.instructions.append(f"{else_label}:")
            if len(node.children) == 3:
                self._statement(node.children[2])
                self.instructions.append(f"{end_label}:")
        elif node.kind == NodeKind.WHILE:
            condition, body = node.children
            start_label = self._label()
            exit_label = self._label()
            self.instructions.append(f"{start_label}:")
            self._emit(f"ifFalse {self._expression(condition)} goto {exit_label}")
            self._loop_exit_labels.append(exit_label)
            self._statement(body)
            self._loop_exit_labels.pop()
            self._emit(f"goto {start_label}")
            self.instructions.append(f"{exit_label}:")
        elif node.kind == NodeKind.BLOCK:
            for child in node.children:
                self._statement(child)
        elif node.kind == NodeKind.BREAK:
            if not self._loop_exit_labels:
                raise CituCodeGenerationError(node.line, "'nikal' used outside 'jabtak'")
            self._emit(f"goto {self._loop_exit_labels[-1]}")
        elif node.kind == NodeKind.PRINT:
            self._emit(f"print {self._expression(node.children[0])}")
        else:
            raise CituCodeGenerationError(
                node.line, f"unexpected statement node '{node.kind.value}'"
            )

    def _expression(self, node: ASTNode) -> str:
        if node.kind in (NodeKind.INT_LIT, NodeKind.REAL_LIT, NodeKind.CHAR_LIT):
            return node.text
        if node.kind == NodeKind.VAR:
            return node.text
        if node.kind == NodeKind.INDEX:
            index = self._expression(node.children[0])
            result = self._temporary()
            self._emit(f"{result} = {node.text}[{index}]")
            return result
        if node.kind == NodeKind.UNARY_OP:
            operand = self._expression(node.children[0])
            result = self._temporary()
            operator = "NOT" if node.text == "nahi" else "NEG"
            self._emit(f"{result} = {operator} {operand}")
            return result
        if node.kind == NodeKind.BINARY_OP:
            left = self._expression(node.children[0])
            right = self._expression(node.children[1])
            result = self._temporary()
            operator = "==" if node.text == "=" else node.text
            self._emit(f"{result} = {left} {operator} {right}")
            return result
        raise CituCodeGenerationError(
            node.line, f"unexpected expression node '{node.kind.value}'"
        )


def generate_tac(program: ASTNode) -> list[str]:
    return CodeGenerator().generate(program)


def format_tac(instructions: list[str]) -> str:
    return "\n".join(instructions)
