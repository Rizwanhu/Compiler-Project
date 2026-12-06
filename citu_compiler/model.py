from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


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
