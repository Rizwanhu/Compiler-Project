from pathlib import Path

from .lexer import Lexer, Token
from .model import ASTNode
from .parser import Parser


def compile_file(path: str) -> tuple[list[Token], ASTNode]:
    source = Path(path).read_text(encoding="utf-8")
    tokens = Lexer(source).tokenize()
    ast = Parser(tokens).parse()
    return tokens, ast
