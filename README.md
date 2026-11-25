# Citu Compiler: Documentation

| File | Submission item |
|---|---|
| 01_example_programs.md, examples/*.citu | 1. Example programs (3) |
| 02_grammar.md | 2. Language grammar |
| 03_data_structures.md | 3. Data structures |
| 04_intermediate_formats.md | 4. Intermediate file formats |

## Lexer and Parser

Run the lexer and parser for a Citu source file:

```powershell
python citu_compiler.py first_zero.citu
```

This writes `first_zero.tok`, `first_zero.ast`, `first_zero.sym`, and
`first_zero.typed.ast`. Use `--tokens` or `--ast` to print only one stage;
use `--semantic` to print the symbol table and typed AST.

Run the tests:

```powershell
python -m unittest test_citu_compiler.py
```

The full pipeline also performs semantic analysis. It writes `.sym` and
`.typed.ast` outputs after successful lexing, parsing, and type checking.
Print the symbol table and typed AST directly with:

```powershell
python citu_compiler.py sum_average.citu --semantic
```

