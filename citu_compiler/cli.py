from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .codegen import CituCodeGenerationError, CodeGenerator, format_tac
from .executable import CituExecutableError, generate_object
from .formatting import format_ast, format_symbols, format_tokens
from .lexer import CituLexError, Lexer
from .linker import CituLinkError, link_objects
from .model import CituSyntaxError
from .optimizer import TACOptimizer
from .parser import Parser
from .runtime import CituExecutionError, execute
from .semantic import CituSemanticError, SemanticAnalyzer


def main(argv: Optional[list[str]] = None) -> int:
    arg_parser = argparse.ArgumentParser(
        description="Compile, link, and run Citu programs"
    )
    arg_parser.add_argument("input", nargs="?", help="Citu source or executable file")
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
    output_group.add_argument(
        "--object", action="store_true", help="write a relocatable .cobj file"
    )
    output_group.add_argument(
        "--exe", action="store_true", help="generate and link a .cxe executable"
    )
    output_group.add_argument(
        "--run", action="store_true", help="build and immediately run the program"
    )
    output_group.add_argument(
        "--execute", action="store_true", help="run a previously linked .cxe file"
    )
    arg_parser.add_argument(
        "--link",
        nargs="+",
        metavar="OBJECT",
        help="link one or more .cobj files into an executable",
    )
    arg_parser.add_argument(
        "-o", "--output", help="output path for --object, --exe, --run, or --link"
    )
    args = arg_parser.parse_args(argv)

    if args.link is not None:
        if args.input is not None or any(
            (
                args.tokens,
                args.ast,
                args.semantic,
                args.codegen,
                args.optimized,
                args.object,
                args.exe,
                args.run,
                args.execute,
            )
        ):
            arg_parser.error(
                "--link cannot be combined with a source input or output mode"
            )
        try:
            objects = [_read_json(Path(path)) for path in args.link]
            executable = link_objects(objects)
            output_path = (
                Path(args.output)
                if args.output
                else Path(args.link[0]).with_suffix(".cxe")
            )
            _write_json(output_path, executable)
        except (OSError, json.JSONDecodeError, CituLinkError) as error:
            print(f"link error: {error}", file=sys.stderr)
            return 1
        print(f"Linked {len(args.link)} object file(s) -> {output_path}")
        return 0

    if args.input is None:
        arg_parser.error("an input source or executable file is required")
    input_path = Path(args.input)
    if args.output and not (args.object or args.exe or args.run):
        arg_parser.error("--output requires --object, --exe, --run, or --link")

    if args.execute:
        try:
            execute(_read_json(input_path))
        except (OSError, json.JSONDecodeError, CituExecutionError) as error:
            print(f"execution error: {error}", file=sys.stderr)
            return 1
        return 0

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
    elif args.object or args.exe or args.run:
        try:
            object_file = generate_object(optimized_tac.splitlines(), symbols)
            if args.object:
                output_path = (
                    Path(args.output)
                    if args.output
                    else input_path.with_suffix(".cobj")
                )
                _write_json(output_path, object_file)
                print(f"Generated object file -> {output_path}")
            else:
                executable = link_objects([object_file])
                output_path = (
                    Path(args.output)
                    if args.output
                    else input_path.with_suffix(".cxe")
                )
                _write_json(output_path, executable)
                if args.run:
                    execute(executable)
                else:
                    print(f"Generated executable -> {output_path}")
        except (OSError, CituExecutableError, CituLinkError, CituExecutionError) as error:
            print(f"compiler error: {error}", file=sys.stderr)
            return 1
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


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, content: object) -> None:
    path.write_text(
        json.dumps(content, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
