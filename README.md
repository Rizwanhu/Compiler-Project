# Citu Compiler

| File | Submission item |
|---|---|
| 01_example_programs.md, examples/*.citu | 1. Example programs (3) |
| 02_grammar.md | 2. Language grammar |
| 03_data_structures.md | 3. Data structures |
| 04_intermediate_formats.md | 4. Intermediate file formats |

## Compiler stages

Run the compiler on a Citu source file:

```powershell
python citu_compiler.py first_zero.citu
```

The component package is organized by compiler responsibility:

| Module | Responsibility |
|---|---|
| `citu_compiler/model.py` | Tokens, AST nodes, symbols, and compiler errors |
| `citu_compiler/lexer.py` | Lexical analysis |
| `citu_compiler/parser.py` | Parsing and AST construction |
| `citu_compiler/semantic.py` | Type checking and symbol layout |
| `citu_compiler/codegen.py` | Three-address code generation |
| `citu_compiler/optimizer.py` | Local TAC simplification and copy propagation |
| `citu_compiler/formatting.py` | Human-readable compiler output |
| `citu_compiler/pipeline.py` | File-to-AST helper |
| `citu_compiler/cli.py` | Command-line interface |

The full pipeline writes `.tok`, `.ast`, `.sym`, `.typed.ast`, `.tac`, and
`.opt.tac` files. `.tac` preserves the generated code; `.opt.tac` contains the
slightly optimized version. Use `--codegen` or `--optimized` to print either
version directly.

```powershell
python citu_compiler.py first_zero.citu --codegen
python citu_compiler.py first_zero.citu --optimized
```

Run the tests:

```powershell
python -m unittest test_citu_compiler.py
```

The full pipeline performs semantic analysis before generating TAC. Print the
symbol table and typed AST directly with:

```powershell
python citu_compiler.py sum_average.citu --semantic
```

