from .codegen import CituCodeGenerationError, CodeGenerator, format_tac, generate_tac
from .formatting import format_ast, format_symbols, format_tokens
from .lexer import CituLexError, KEYWORDS, Lexer, Token, TokenType, lex
from .model import (
    ASTNode,
    CituSemanticError,
    CituSyntaxError,
    INTEGER_TYPES,
    NodeKind,
    NUMERIC_TYPES,
    Symbol,
    TYPE_SIZE_BYTES,
    TYPE_TOKENS,
)
from .parser import Parser, parse
from .pipeline import compile_file
from .semantic import SemanticAnalyzer, analyze
from .optimizer import TACOptimizer, optimize_tac
from .cli import main

__all__ = [
    "ASTNode",
    "CituCodeGenerationError",
    "CituLexError",
    "CituSemanticError",
    "CituSyntaxError",
    "CodeGenerator",
    "INTEGER_TYPES",
    "KEYWORDS",
    "Lexer",
    "NodeKind",
    "NUMERIC_TYPES",
    "Parser",
    "SemanticAnalyzer",
    "Symbol",
    "TACOptimizer",
    "TYPE_SIZE_BYTES",
    "TYPE_TOKENS",
    "Token",
    "TokenType",
    "analyze",
    "compile_file",
    "format_ast",
    "format_symbols",
    "format_tac",
    "format_tokens",
    "generate_tac",
    "lex",
    "main",
    "parse",
    "optimize_tac",
]
