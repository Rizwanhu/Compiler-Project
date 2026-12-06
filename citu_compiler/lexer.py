from __future__ import annotations

from .model import CituLexError, Token, TokenType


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
