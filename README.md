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

This writes `first_zero.tok` and `first_zero.ast`. Use `--tokens` or `--ast`
to print only one stage instead.

Run the tests:

```powershell
python -m unittest test_citu_compiler.py
```

