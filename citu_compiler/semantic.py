from __future__ import annotations

from typing import Optional

from .model import ASTNode, CituSemanticError, INTEGER_TYPES, NUMERIC_TYPES, NodeKind, Symbol, TYPE_SIZE_BYTES


class SemanticAnalyzer:
    """Checks Citu declarations and types, annotating expression AST nodes."""

    def __init__(self):
        self.symbols: dict[str, Symbol] = {}
        self._next_offset = 0
        self._loop_depth = 0

    def analyze(self, program: ASTNode) -> dict[str, Symbol]:
        if program.kind != NodeKind.PROGRAM:
            raise ValueError("semantic analysis requires a Program AST node")
        self.symbols = {}
        self._next_offset = 0
        self._loop_depth = 0
        for node in program.children:
            self._analyze_statement(node)
        return self.symbols

    def _analyze_statement(self, node: ASTNode) -> None:
        if node.kind == NodeKind.VAR_DECL:
            self._analyze_declaration(node)
        elif node.kind == NodeKind.ASSIGN:
            target, value = node.children
            target_type, symbol = self._analyze_lvalue(target)
            value_type = self._analyze_expression(value)
            self._check_assignment(target_type, value_type, value, node.line)
            symbol.initialized = True
        elif node.kind == NodeKind.IF:
            self._check_condition(node.children[0])
            self._analyze_statement(node.children[1])
            if len(node.children) == 3:
                self._analyze_statement(node.children[2])
        elif node.kind == NodeKind.WHILE:
            self._check_condition(node.children[0])
            self._loop_depth += 1
            self._analyze_statement(node.children[1])
            self._loop_depth -= 1
        elif node.kind == NodeKind.BLOCK:
            for child in node.children:
                self._analyze_statement(child)
        elif node.kind == NodeKind.BREAK:
            if self._loop_depth == 0:
                raise CituSemanticError(node.line, "'nikal' used outside 'jabtak'")
        elif node.kind == NodeKind.PRINT:
            self._analyze_expression(node.children[0])
        else:
            raise CituSemanticError(node.line, f"unexpected statement node '{node.kind.value}'")

    def _analyze_declaration(self, node: ASTNode) -> None:
        name, array_size = self._declaration_name_and_size(node)
        if name in self.symbols:
            previous_line = self.symbols[name].line
            raise CituSemanticError(
                node.line,
                f"'{name}' is already declared on line {previous_line}",
            )
        if node.data_type not in TYPE_SIZE_BYTES:
            raise CituSemanticError(node.line, f"unknown type '{node.data_type}'")
        if array_size is not None and array_size <= 0:
            raise CituSemanticError(node.line, f"array '{name}' must have a positive size")

        kind = "array" if array_size is not None else "scalar"
        count = array_size if array_size is not None else 1
        size_bytes = TYPE_SIZE_BYTES[node.data_type] * count
        symbol = Symbol(
            name=name,
            data_type=node.data_type,
            kind=kind,
            array_size=array_size or 0,
            offset=self._next_offset,
            size_bytes=size_bytes,
            line=node.line,
            initialized=bool(node.children),
        )
        self.symbols[name] = symbol
        self._next_offset += size_bytes

        if node.children:
            if kind == "array":
                raise CituSemanticError(node.line, f"array '{name}' cannot have a scalar initializer")
            value_type = self._analyze_expression(node.children[0])
            self._check_assignment(node.data_type, value_type, node.children[0], node.line)

    def _declaration_name_and_size(self, node: ASTNode) -> tuple[str, Optional[int]]:
        if "[" not in node.text:
            return node.text, None
        name, raw_size = node.text[:-1].split("[", 1)
        try:
            return name, int(raw_size)
        except ValueError as error:
            raise CituSemanticError(node.line, f"invalid array size for '{name}'") from error

    def _lookup(self, name: str, line: int) -> Symbol:
        symbol = self.symbols.get(name)
        if symbol is None:
            raise CituSemanticError(line, f"'{name}' used before it is declared")
        return symbol

    def _analyze_lvalue(self, node: ASTNode) -> tuple[str, Symbol]:
        symbol = self._lookup(node.text, node.line)
        if node.kind == NodeKind.VAR:
            if symbol.kind == "array":
                raise CituSemanticError(node.line, f"array '{symbol.name}' requires an index")
            node.data_type = symbol.data_type
            return symbol.data_type, symbol
        if node.kind == NodeKind.INDEX:
            if symbol.kind != "array":
                raise CituSemanticError(node.line, f"'{symbol.name}' is not an array")
            index_type = self._analyze_expression(node.children[0])
            if index_type not in INTEGER_TYPES:
                raise CituSemanticError(node.line, f"index of '{symbol.name}' must be an integer")
            node.data_type = symbol.data_type
            return symbol.data_type, symbol
        raise CituSemanticError(node.line, "invalid assignment target")

    def _analyze_expression(self, node: ASTNode) -> str:
        if node.kind == NodeKind.INT_LIT:
            node.data_type = "int32"
        elif node.kind == NodeKind.REAL_LIT:
            node.data_type = "real"
        elif node.kind == NodeKind.CHAR_LIT:
            node.data_type = "char"
        elif node.kind == NodeKind.VAR:
            symbol = self._lookup(node.text, node.line)
            if symbol.kind == "array":
                raise CituSemanticError(node.line, f"array '{symbol.name}' requires an index")
            node.data_type = symbol.data_type
        elif node.kind == NodeKind.INDEX:
            symbol = self._lookup(node.text, node.line)
            if symbol.kind != "array":
                raise CituSemanticError(node.line, f"'{symbol.name}' is not an array")
            index_type = self._analyze_expression(node.children[0])
            if index_type not in INTEGER_TYPES:
                raise CituSemanticError(node.line, f"index of '{symbol.name}' must be an integer")
            node.data_type = symbol.data_type
        elif node.kind == NodeKind.UNARY_OP:
            operand_type = self._analyze_expression(node.children[0])
            if node.text == "-":
                if operand_type not in NUMERIC_TYPES:
                    raise CituSemanticError(node.line, "unary '-' requires a numeric operand")
                node.data_type = operand_type
            else:
                if operand_type not in NUMERIC_TYPES and operand_type != "char":
                    raise CituSemanticError(node.line, "'nahi' requires a scalar operand")
                node.data_type = "int32"
        elif node.kind == NodeKind.BINARY_OP:
            left_type = self._analyze_expression(node.children[0])
            right_type = self._analyze_expression(node.children[1])
            node.data_type = self._binary_result_type(node, left_type, right_type)
        else:
            raise CituSemanticError(node.line, f"unexpected expression node '{node.kind.value}'")
        if node.data_type is None:
            raise CituSemanticError(node.line, "could not determine expression type")
        return node.data_type

    def _binary_result_type(self, node: ASTNode, left: str, right: str) -> str:
        operator = node.text
        if operator in ("+", "-", "*", "/", "%"):
            if left not in NUMERIC_TYPES or right not in NUMERIC_TYPES:
                raise CituSemanticError(node.line, f"operator '{operator}' requires numeric operands")
            if operator == "%" and (left not in INTEGER_TYPES or right not in INTEGER_TYPES):
                raise CituSemanticError(node.line, "operator '%' requires integer operands")
            if operator == "/" and (left == "real" or right == "real"):
                return "real"
            return self._promote_integer_types(left, right)

        if operator in ("=", "!=", "<", ">", "<=", ">="):
            numeric_comparison = left in NUMERIC_TYPES and right in NUMERIC_TYPES
            char_equality = left == right == "char" and operator in ("=", "!=")
            if not numeric_comparison and not char_equality:
                raise CituSemanticError(
                    node.line,
                    f"operator '{operator}' cannot compare '{left}' with '{right}'",
                )
            return "int32"

        if left not in NUMERIC_TYPES or right not in NUMERIC_TYPES:
            raise CituSemanticError(node.line, f"operator '{operator}' requires numeric operands")
        return "int32"

    @staticmethod
    def _promote_integer_types(left: str, right: str) -> str:
        if left == "real" or right == "real":
            return "real"
        if left == right:
            return left
        if "32" in left or "32" in right:
            return "int32"
        return "int16"

    def _check_condition(self, node: ASTNode) -> None:
        condition_type = self._analyze_expression(node)
        if condition_type not in NUMERIC_TYPES and condition_type != "char":
            raise CituSemanticError(node.line, "condition must be a scalar value")

    def _check_assignment(
        self,
        target_type: str,
        value_type: str,
        value: ASTNode,
        line: int,
    ) -> None:
        if target_type == value_type:
            pass
        elif target_type in INTEGER_TYPES and value_type in INTEGER_TYPES:
            pass
        elif target_type == "real" and value_type in INTEGER_TYPES:
            pass
        else:
            raise CituSemanticError(
                line,
                f"cannot assign '{value_type}' to '{target_type}'",
            )

        if target_type in ("uint16", "uint32") and self._is_negative_integer_constant(value):
            raise CituSemanticError(line, f"negative constant cannot be assigned to '{target_type}'")

    def _is_negative_integer_constant(self, node: ASTNode) -> bool:
        value = self._integer_constant_value(node)
        return value is not None and value < 0

    def _integer_constant_value(self, node: ASTNode) -> Optional[int]:
        if node.kind == NodeKind.INT_LIT:
            return int(node.text)
        if node.kind == NodeKind.UNARY_OP and node.text in ("-", "+"):
            operand = self._integer_constant_value(node.children[0])
            if operand is None:
                return None
            return -operand if node.text == "-" else operand
        if node.kind == NodeKind.BINARY_OP and node.text in ("+", "-", "*", "/", "%"):
            left = self._integer_constant_value(node.children[0])
            right = self._integer_constant_value(node.children[1])
            if left is None or right is None:
                return None
            if node.text == "+":
                return left + right
            if node.text == "-":
                return left - right
            if node.text == "*":
                return left * right
            if right == 0:
                return None
            quotient = abs(left) // abs(right)
            if (left < 0) != (right < 0):
                quotient = -quotient
            if node.text == "/":
                return quotient
            return left - quotient * right
        return None


def analyze(program: ASTNode) -> dict[str, Symbol]:
    return SemanticAnalyzer().analyze(program)
