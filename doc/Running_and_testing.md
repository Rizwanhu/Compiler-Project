# Running and Testing the Citu Compiler

## Requirements

- Python 3.10 or newer
- No third-party Python packages
- Run commands from the repository root (`D:\ml\COMPILER` in the supplied
  workspace)

The compiler emits portable JSON `.cxe` files for the included Citu virtual
machine. These are not native Windows `.exe` programs; use `--execute` or
`--run` to execute them through the compiler.

## Compiler commands

The command shape is:

```powershell
python citu_compiler.py <input> [mode] [-o <output>]
```

| Command | What it does |
|---|---|
| `python citu_compiler.py first_zero.citu` | Runs all front-end and optimization stages, then writes `.tok`, `.ast`, `.sym`, `.typed.ast`, `.tac`, and `.opt.tac` beside the source. |
| `python citu_compiler.py first_zero.citu --tokens` | Lexes the source and prints its token stream. |
| `python citu_compiler.py first_zero.citu --ast` | Lexes, parses, and prints the AST. |
| `python citu_compiler.py first_zero.citu --semantic` | Performs semantic analysis and prints the symbol table and typed AST. |
| `python citu_compiler.py first_zero.citu --codegen` | Prints unoptimized three-address code (TAC). |
| `python citu_compiler.py first_zero.citu --optimized` | Prints optimized TAC. Optimizer 1 folds constants and applies safe algebraic identities; optimizer 2 propagates temporary copies while preserving values across assignments and control-flow boundaries. |
| `python citu_compiler.py first_zero.citu --object` | Writes `first_zero.cobj`, a relocatable object containing optimized instructions and symbol metadata. Use `-o path.cobj` to choose another path. |
| `python citu_compiler.py first_zero.citu --exe` | Generates and links the source into `first_zero.cxe`. Use `-o path.cxe` to choose another path. |
| `python citu_compiler.py first_zero.citu --run` | Builds a `.cxe` file beside the source and runs it immediately. Program output is printed to the terminal. |
| `python citu_compiler.py first_zero.cxe --execute` | Runs an already linked `.cxe` file. |
| `python citu_compiler.py --link one.cobj two.cobj -o combined.cxe` | Links object files into one executable. Without `-o`, the output uses the first object file's name with a `.cxe` extension. |

Linking concatenates top-level program instructions and relocates labels and
compiler temporaries. Global variables must have unique names across linked
objects; the language does not currently have functions, imports, or external
symbol declarations.

## Build and smoke-test examples

Run the complete unit-test suite:

```powershell
python -m unittest test_citu_compiler.py
```

Expected result: all tests pass, including source parsing, semantic analysis,
optimization, object generation, linking, execution, and runtime error cases.

Run the supplied programs through the complete compiler and runtime:

```powershell
python citu_compiler.py first_zero.citu --run
```

Expected program output:

```text
2
```

The program finds the first zero at array index 2.

```powershell
python citu_compiler.py sum_average.citu --run
```

Expected program output:

```text
55
5.5
```

The `--run` command also creates `first_zero.cxe` or `sum_average.cxe`.
Confirm a saved executable can be run independently:

```powershell
python citu_compiler.py first_zero.cxe --execute
```

This prints `2` again. The `.cxe` files are JSON and can be inspected with a
text editor; their format identifier is `citu-executable-v1`. Relocatable
`.cobj` files use the `citu-object-v1` format.

## Compile, link, and execute separate objects

Each object represents a top-level Citu program. The sample commands below
demonstrate the supported multi-object workflow. Object files share one global
namespace, so use distinct variable names (the two supplied examples both
declare `i` and cannot be linked together):

```powershell
python citu_compiler.py first_zero.citu --object
python -c "from pathlib import Path; Path('extra.citu').write_text('int32 extra medalo 7; likho(extra);', encoding='utf-8')"
python citu_compiler.py extra.citu --object
python citu_compiler.py --link first_zero.cobj extra.cobj -o examples.cxe
python citu_compiler.py examples.cxe --execute
```

The linked program runs the first object's top-level statements followed by
the second object's. Expected output is `2` followed by `7`.

## Intermediate and generated files

- `.tok`: lexer tokens
- `.ast`: parsed syntax tree
- `.sym`: semantic symbol table
- `.typed.ast`: AST after semantic analysis
- `.tac`: generated three-address code
- `.opt.tac`: optimized three-address code
- `.cobj`: relocatable JSON object
- `.cxe`: linked JSON executable for the included virtual machine
