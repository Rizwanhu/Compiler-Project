from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

from .codegen import CituCodeGenerationError, CodeGenerator, format_tac
from .formatting import format_ast, format_symbols, format_tokens
from .lexer import CituLexError, Lexer
from .model import CituSyntaxError
from .optimizer import TACOptimizer
from .parser import Parser
from .semantic import CituSemanticError, SemanticAnalyzer


def main(argv: Optional[list[str]] = None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Citu lexer, parser, semantic analyzer, TAC generator, and optimizer"
    )
    arg_parser.add_argument("input", help="Citu source file")
    output_group = arg_parser.add_mutually_exclusive_group()
    output_group.add_argument("--tokens", action="store_true", help="print tokens only")
    output_group.add_argument("--ast", action="store_true", help="parse and print AST only")
    output_group.add_argument(
        "--semantic", action="store_true", help="print symbol table and typed AST"
    )
    output_group.add_argument(
        "--codegen", action="store_true", help="print generated three-address code"
    )
    output_group.add_argument(
        "--optimized", action="store_true", help="print optimized three-address code"
    )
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
        instructions = CodeGenerator().generate(ast)
        tac = format_tac(instructions)
        optimized_tac = format_tac(TACOptimizer(symbols).optimize(instructions))
    except CituLexError as error:
        print(f"{error.line}:{error.column}: {error.message}", file=sys.stderr)
        return 1
    except (CituSyntaxError, CituSemanticError, CituCodeGenerationError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1

    if args.semantic:
        print(format_symbols(symbols))
        print()
        print(format_ast(ast))
    elif args.codegen:
        print(tac)
    elif args.optimized:
        print(optimized_tac)
    else:
        outputs = {
            input_path.with_suffix(".tok"): format_tokens(tokens),
            input_path.with_suffix(".ast"): format_ast(ast),
            input_path.with_suffix(".sym"): format_symbols(symbols),
            input_path.with_suffix(".typed.ast"): format_ast(ast),
            input_path.with_suffix(".tac"): tac,
            input_path.with_suffix(".opt.tac"): optimized_tac,
        }
        try:
            for output_path, content in outputs.items():
                output_path.write_text(content + "\n", encoding="utf-8")
        except OSError as error:
            print(f"error writing compiler output: {error}", file=sys.stderr)
            return 1
    return 0
