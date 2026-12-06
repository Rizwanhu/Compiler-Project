from __future__ import annotations

from typing import Iterable

from .model import ASTNode, NodeKind, Symbol
from .lexer import Token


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
