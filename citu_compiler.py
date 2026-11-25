from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Iterable, Optional


class TokenType(str, Enum):
    KW_INT16 = "KW_INT16"
    KW_INT32 = "KW_INT32"
    KW_UINT16 = "KW_UINT16"
    KW_UINT32 = "KW_UINT32"
    KW_REAL = "KW_REAL"
    KW_CHAR = "KW_CHAR"
    KW_JABTAK = "KW_JABTAK"
    KW_AGAR = "KW_AGAR"
    KW_WARNA = "KW_WARNA"
    KW_NIKAL = "KW_NIKAL"
    KW_SHRO = "KW_SHRO"
    KW_KHATAM = "KW_KHATAM"
    KW_MEDALO = "KW_MEDALO"
    KW_LIKHO = "KW_LIKHO"
    KW_AUR = "KW_AUR"
    KW_YA = "KW_YA"
    KW_NAHI = "KW_NAHI"
    IDENT = "IDENT"
    INT_LIT = "INT_LIT"
    REAL_LIT = "REAL_LIT"
    CHAR_LIT = "CHAR_LIT"
    PLUS = "PLUS"
    MINUS = "MINUS"
    STAR = "STAR"
    SLASH = "SLASH"
    PERCENT = "PERCENT"
    EQ = "EQ"
    NE = "NE"
    LT = "LT"
    GT = "GT"
    LE = "LE"
    GE = "GE"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    LBRACKET = "LBRACKET"
    RBRACKET = "RBRACKET"
    SEMI = "SEMI"
    EOF = "EOF"


KEYWORDS = {
    "int16": TokenType.KW_INT16,
    "int32": TokenType.KW_INT32,
    "uint16": TokenType.KW_UINT16,
    "uint32": TokenType.KW_UINT32,
    "real": TokenType.KW_REAL,
    "char": TokenType.KW_CHAR,
    "jabtak": TokenType.KW_JABTAK,
    "agar": TokenType.KW_AGAR,
    "warna": TokenType.KW_WARNA,
    "nikal": TokenType.KW_NIKAL,
    "shro": TokenType.KW_SHRO,
    "khatam": TokenType.KW_KHATAM,
    "medalo": TokenType.KW_MEDALO,
    "likho": TokenType.KW_LIKHO,
    "aur": TokenType.KW_AUR,
    "ya": TokenType.KW_YA,
    "nahi": TokenType.KW_NAHI,
}


@dataclass(frozen=True)
class Token:
    type: TokenType
    lexeme: str
    line: int
    column: int


class CituLexError(Exception):
    def __init__(self, line: int, column: int, message: str):
        super().__init__(message)
        self.line = line
        self.column = column
        self.message = message


class Lexer:
    def __init__(self, source: str):
        self.source = source
        self.index = 0
        self.line = 1
        self.column = 1

    def _peek(self, offset: int = 0) -> str:
        position = self.index + offset
        return self.source[position] if position < len(self.source) else "\0"

    def _advance(self) -> str:
        char = self._peek()
        self.index += 1
        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1
        return char

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []
        one_char = {
            "+": TokenType.PLUS,
            "-": TokenType.MINUS,
            "*": TokenType.STAR,
            "/": TokenType.SLASH,
            "%": TokenType.PERCENT,
            "=": TokenType.EQ,
            "<": TokenType.LT,
            ">": TokenType.GT,
            "(": TokenType.LPAREN,
            ")": TokenType.RPAREN,
            "[": TokenType.LBRACKET,
            "]": TokenType.RBRACKET,
            ";": TokenType.SEMI,
        }

        while self._peek() != "\0":
            char = self._peek()
            if char in " \t\r\n":
                self._advance()
                continue
            if char == "/" and self._peek(1) == "/":
                while self._peek() not in ("\0", "\n"):
                    self._advance()
                continue

            line, column = self.line, self.column

            if char.isalpha() or char == "_":
                start = self.index
                while self._peek().isalnum() or self._peek() == "_":
                    self._advance()
                lexeme = self.source[start:self.index]
                tokens.append(Token(KEYWORDS.get(lexeme, TokenType.IDENT), lexeme, line, column))
                continue

            if char.isdigit():
                start = self.index
                while self._peek().isdigit():
                    self._advance()
                if self._peek() == "." and self._peek(1).isdigit():
                    self._advance()
                    while self._peek().isdigit():
                        self._advance()
                    token_type = TokenType.REAL_LIT
                else:
                    token_type = TokenType.INT_LIT
                lexeme = self.source[start:self.index]
                tokens.append(Token(token_type, lexeme, line, column))
                continue

            if char == "'":
                self._advance()
                if self._peek() == "\0" or self._peek() == "\n":
                    raise CituLexError(line, column, "unterminated character literal")
                value = self._advance()
                if self._peek() != "'":
                    raise CituLexError(line, column, "character literal must contain exactly one character")
                self._advance()
                tokens.append(Token(TokenType.CHAR_LIT, "'" + value + "'", line, column))
                continue

            if char == "!" and self._peek(1) == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.NE, "!=", line, column))
                continue
            if char == "<" and self._peek(1) == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.LE, "<=", line, column))
                continue
            if char == ">" and self._peek(1) == "=":
                self._advance()
                self._advance()
                tokens.append(Token(TokenType.GE, ">=", line, column))
                continue
            if char in one_char:
                self._advance()
                tokens.append(Token(one_char[char], char, line, column))
                continue

            raise CituLexError(line, column, "unexpected character " + repr(char))

        tokens.append(Token(TokenType.EOF, "", self.line, self.column))
        return tokens

    lex = tokenize


def lex(source: str) -> list[Token]:
    return Lexer(source).tokenize()


class NodeKind(str, Enum):
    PROGRAM = "Program"
    VAR_DECL = "VarDecl"
    ASSIGN = "Assign"
    IF = "If"
    WHILE = "While"
    BLOCK = "Block"
    BREAK = "Break"
    PRINT = "Print"
    BINARY_OP = "BinaryOp"
    UNARY_OP = "UnaryOp"
    INDEX = "Index"
    VAR = "Var"
    INT_LIT = "IntLit"
    REAL_LIT = "RealLit"
    CHAR_LIT = "CharLit"


@dataclass
class ASTNode:
    kind: NodeKind
    line: int
    text: str = ""
    data_type: Optional[str] = None
    children: list["ASTNode"] = field(default_factory=list)


class CituSyntaxError(Exception):
    def __init__(self, line: int, column: int, message: str):
        super().__init__(f"{line}:{column}: {message}")
        self.line = line
        self.column = column
        self.message = message


class CituSemanticError(Exception):
    def __init__(self, line: int, message: str):
        super().__init__(f"{line}: semantic error: {message}")
        self.line = line
        self.message = message


@dataclass
class Symbol:
    name: str
    data_type: str
    kind: str
    array_size: int
    offset: int
    size_bytes: int
    line: int
    initialized: bool


TYPE_TOKENS = {
    TokenType.KW_INT16, TokenType.KW_INT32,
    TokenType.KW_UINT16, TokenType.KW_UINT32,
    TokenType.KW_REAL, TokenType.KW_CHAR,
}


class Parser:
    def __init__(self, tokens: Iterable[Token]):
        self.tokens = list(tokens)
        self.index = 0
        self.loop_depth = 0

    def _current(self) -> Token:
        return self.tokens[self.index]

    def _match(self, *types: TokenType) -> Optional[Token]:
        if self._current().type in types:
            token = self._current()
            self.index += 1
            return token
        return None

    def _expect(self, token_type: TokenType, description: str) -> Token:
        token = self._current()
        if token.type != token_type:
            raise CituSyntaxError(
                token.line, token.column,
                f"expected {description}, found {token.lexeme or token.type.value}",
            )
        self.index += 1
        return token

    def parse(self) -> ASTNode:
        children: list[ASTNode] = []
        while self._current().type != TokenType.EOF:
            if self._current().type in TYPE_TOKENS:
                children.append(self._declaration())
            else:
                children.append(self._statement())
        first = self.tokens[0] if self.tokens else Token(TokenType.EOF, "", 1, 1)
        return ASTNode(NodeKind.PROGRAM, first.line, children=children)

    def _declaration(self) -> ASTNode:
        type_token = self._expect_type()
        name = self._expect(TokenType.IDENT, "identifier")
        node = ASTNode(NodeKind.VAR_DECL, name.line, name.lexeme)
        node.data_type = type_token.lexeme

        if self._match(TokenType.LBRACKET):
            size = self._expect(TokenType.INT_LIT, "array size")
            node.text = f"{name.lexeme}[{size.lexeme}]"
            self._expect(TokenType.RBRACKET, "']'")

        if self._match(TokenType.KW_MEDALO):
            node.children.append(self._expression())
        self._expect(TokenType.SEMI, "';'")
        return node

    def _expect_type(self) -> Token:
        token = self._current()
        if token.type not in TYPE_TOKENS:
            raise CituSyntaxError(token.line, token.column, "expected type, found " + (token.lexeme or token.type.value))
        self.index += 1
        return token

    def _statement(self) -> ASTNode:
        token = self._current()
        if token.type == TokenType.IDENT:
            name = self._expect(TokenType.IDENT, "identifier")
            lvalue = ASTNode(NodeKind.VAR, name.line, name.lexeme)
            if self._match(TokenType.LBRACKET):
                index = self._expression()
                self._expect(TokenType.RBRACKET, "']'")
                lvalue = ASTNode(NodeKind.INDEX, name.line, name.lexeme, children=[index])
            self._expect(TokenType.KW_MEDALO, "'medalo'")
            expr = self._expression()
            self._expect(TokenType.SEMI, "';'")
            return ASTNode(NodeKind.ASSIGN, name.line, children=[lvalue, expr])

        if self._match(TokenType.KW_AGAR):
            line = token.line
            self._expect(TokenType.LPAREN, "'('")
            condition = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            then_block = self._block()
            node = ASTNode(NodeKind.IF, line, children=[condition, then_block])
            if self._match(TokenType.KW_WARNA):
                node.children.append(self._block())
            return node

        if self._match(TokenType.KW_JABTAK):
            line = token.line
            self._expect(TokenType.LPAREN, "'('")
            condition = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            self.loop_depth += 1
            body = self._block()
            self.loop_depth -= 1
            return ASTNode(NodeKind.WHILE, line, children=[condition, body])

        if self._match(TokenType.KW_NIKAL):
            line = token.line
            if self.loop_depth == 0:
                raise CituSyntaxError(line, token.column, "'nikal' used outside 'jabtak'")
            self._expect(TokenType.SEMI, "';'")
            return ASTNode(NodeKind.BREAK, line)

        if self._match(TokenType.KW_LIKHO):
            line = token.line
            self._expect(TokenType.LPAREN, "'('")
            expr = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            self._expect(TokenType.SEMI, "';'")
            return ASTNode(NodeKind.PRINT, line, children=[expr])

        raise CituSyntaxError(token.line, token.column, "expected statement, found " + (token.lexeme or token.type.value))

    def _block(self) -> ASTNode:
        first = self._expect(TokenType.KW_SHRO, "'shro'")
        children: list[ASTNode] = []
        while self._current().type not in (TokenType.KW_KHATAM, TokenType.EOF):
            children.append(self._statement())
        self._expect(TokenType.KW_KHATAM, "'khatam'")
        return ASTNode(NodeKind.BLOCK, first.line, children=children)

    def _expression(self) -> ASTNode:
        return self._or_expression()

    def _or_expression(self) -> ASTNode:
        node = self._and_expression()
        while self._match(TokenType.KW_YA):
            right = self._and_expression()
            node = ASTNode(NodeKind.BINARY_OP, node.line, "ya", children=[node, right])
        return node

    def _and_expression(self) -> ASTNode:
        node = self._rel_expression()
        while self._match(TokenType.KW_AUR):
            right = self._rel_expression()
            node = ASTNode(NodeKind.BINARY_OP, node.line, "aur", children=[node, right])
        return node

    def _rel_expression(self) -> ASTNode:
        node = self._add_expression()
        relops = (TokenType.EQ, TokenType.NE, TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE)
        if self._current().type in relops:
            op = self._current()
            self.index += 1
            right = self._add_expression()
            node = ASTNode(NodeKind.BINARY_OP, op.line, op.lexeme, children=[node, right])
        return node

    def _add_expression(self) -> ASTNode:
        node = self._mul_expression()
        while self._current().type in (TokenType.PLUS, TokenType.MINUS):
            op = self._current()
            self.index += 1
            right = self._mul_expression()
            node = ASTNode(NodeKind.BINARY_OP, op.line, op.lexeme, children=[node, right])
        return node

    def _mul_expression(self) -> ASTNode:
        node = self._unary_expression()
        while self._current().type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self._current()
            self.index += 1
            right = self._unary_expression()
            node = ASTNode(NodeKind.BINARY_OP, op.line, op.lexeme, children=[node, right])
        return node

    def _unary_expression(self) -> ASTNode:
        if self._current().type in (TokenType.MINUS, TokenType.KW_NAHI):
            op = self._current()
            self.index += 1
            return ASTNode(NodeKind.UNARY_OP, op.line, op.lexeme, children=[self._unary_expression()])
        return self._primary()

    def _primary(self) -> ASTNode:
        token = self._current()
        if token.type == TokenType.INT_LIT:
            self.index += 1
            return ASTNode(NodeKind.INT_LIT, token.line, token.lexeme)
        if token.type == TokenType.REAL_LIT:
            self.index += 1
            return ASTNode(NodeKind.REAL_LIT, token.line, token.lexeme)
        if token.type == TokenType.CHAR_LIT:
            self.index += 1
            return ASTNode(NodeKind.CHAR_LIT, token.line, token.lexeme)
        if token.type == TokenType.IDENT:
            self.index += 1
            if self._match(TokenType.LBRACKET):
                index = self._expression()
                self._expect(TokenType.RBRACKET, "']'")
                return ASTNode(NodeKind.INDEX, token.line, token.lexeme, children=[index])
            return ASTNode(NodeKind.VAR, token.line, token.lexeme)
        if self._match(TokenType.LPAREN):
            expr = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            return expr
        raise CituSyntaxError(token.line, token.column, "expected expression, found " + (token.lexeme or token.type.value))


def parse(source_or_tokens) -> ASTNode:
    if isinstance(source_or_tokens, str):
        tokens = Lexer(source_or_tokens).tokenize()
    else:
        tokens = source_or_tokens
    return Parser(tokens).parse()


NUMERIC_TYPES = {"int16", "int32", "uint16", "uint32", "real"}
INTEGER_TYPES = {"int16", "int32", "uint16", "uint32"}
TYPE_SIZE_BYTES = {
    "int16": 2,
    "int32": 4,
    "uint16": 2,
    "uint32": 4,
    "real": 4,
    "char": 1,
}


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


def format_ast(node: ASTNode, depth: int = 0) -> str:
    indent = "  " * depth
    kind = node.kind.value
    suffix = ""
    if node.kind == NodeKind.PROGRAM:
        line = kind
    elif node.kind == NodeKind.VAR_DECL:
        line = f"{kind} {node.text} : {node.data_type} @{node.line}"
    elif node.kind in (NodeKind.INT_LIT, NodeKind.REAL_LIT, NodeKind.CHAR_LIT):
        line = f"{kind} {node.text} @{node.line}"
    elif node.kind in (NodeKind.BINARY_OP, NodeKind.UNARY_OP):
        line = f"{kind} {node.text}"
        if node.data_type:
            line += f" : {node.data_type}"
        line += f" @{node.line}"
    elif node.kind in (NodeKind.VAR, NodeKind.INDEX):
        line = f"{kind} {node.text}"
        if node.data_type:
            line += f" : {node.data_type}"
        line += f" @{node.line}"
    elif node.text:
        line = f"{kind} {node.text} @{node.line}"
    else:
        line = f"{kind} @{node.line}" if node.line else kind

    lines = [indent + line]
    for child in node.children:
        lines.append(format_ast(child, depth + 1))
    return "\n".join(lines)


def format_tokens(tokens: Iterable[Token]) -> str:
    return "\n".join(
        f"{token.line}  {token.column}  {token.type.value}  {token.lexeme}"
        for token in tokens
    )


def format_symbols(symbols: dict[str, Symbol]) -> str:
    lines = ["# name\ttype\tkind\tsize\toffset\tline"]
    for symbol in symbols.values():
        lines.append(
            f"{symbol.name}\t{symbol.data_type}\t{symbol.kind}\t"
            f"{symbol.size_bytes}\t{symbol.offset}\t{symbol.line}"
        )
    return "\n".join(lines)


def compile_file(path: str) -> tuple[list[Token], ASTNode]:
    source = Path(path).read_text(encoding="utf-8")
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    return tokens, ast


def main(argv: Optional[list[str]] = None) -> int:
    arg_parser = argparse.ArgumentParser(description="Citu lexer, parser, and semantic analyzer")
    arg_parser.add_argument("input", help="Citu source file")
    output_group = arg_parser.add_mutually_exclusive_group()
    output_group.add_argument("--tokens", action="store_true", help="print tokens only")
    output_group.add_argument("--ast", action="store_true", help="parse and print AST only")
    output_group.add_argument("--semantic", action="store_true", help="print symbol table and typed AST")
    args = arg_parser.parse_args(argv)

    input_path = Path(args.input)
    try:
        source = input_path.read_text(encoding="utf-8")
        tokens = Lexer(source).tokenize()
        if args.tokens:
            print(format_tokens(tokens))
            return 0

        ast = Parser(tokens).parse()
        if args.ast:
            print(format_ast(ast))
            return 0

        symbols = SemanticAnalyzer().analyze(ast)
    except (CituLexError, CituSyntaxError, CituSemanticError, OSError) as error:
        if isinstance(error, CituLexError):
            print(f"{error.line}:{error.column}: {error.message}", file=sys.stderr)
        else:
            print(str(error), file=sys.stderr)
        return 1

    if args.semantic:
        print(format_symbols(symbols))
        print()
        print(format_ast(ast))
    else:
        token_path = input_path.with_suffix(".tok")
        ast_path = input_path.with_suffix(".ast")
        symbols_path = input_path.with_suffix(".sym")
        typed_ast_path = input_path.with_suffix(".typed.ast")
        try:
            token_path.write_text(format_tokens(tokens) + "\n", encoding="utf-8")
            ast_path.write_text(format_ast(ast) + "\n", encoding="utf-8")
            symbols_path.write_text(format_symbols(symbols) + "\n", encoding="utf-8")
            typed_ast_path.write_text(format_ast(ast) + "\n", encoding="utf-8")
        except OSError as error:
            print(f"error writing compiler output: {error}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
