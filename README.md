# Citu Compiler Project

Citu is a small, statically checked teaching language with Hindi/Urdu-inspired
keywords. This repository implements a complete educational compiler workflow:
source text is tokenized, parsed into an abstract syntax tree (AST), checked for
semantic errors, translated into three-address code (TAC), optimized, converted
to a relocatable object, linked, and run by a small virtual machine (VM).

This README is both the project overview and a viva preparation guide. It
describes the implementation currently in the repository; the generated
`.cxe` is a portable JSON VM program, **not** a native Windows `.exe`.

## 1. Quick start

Requirements: Python 3.10 or newer. The project uses only the Python standard
library; no package installation or native build step is required.

Open PowerShell in the repository root and run:

```powershell
python --version
python -m unittest test_citu_compiler.py
python citu_compiler.py first_zero.citu --run
```

The test command should report all tests passing. The sample program prints:

```text
2
```

To compile and save an executable artifact, then run it separately:

```powershell
python citu_compiler.py first_zero.citu --exe
python citu_compiler.py first_zero.cxe --execute
```

The saved file is named `first_zero.cxe`. The `--run` command also creates
that file, then runs the program immediately.

## 2. What the language supports

| Area | Citu syntax |
|---|---|
| Types | `int16`, `int32`, `uint16`, `uint32`, `real`, `char` |
| Declaration | `int32 total medalo 0;` |
| Fixed-size array | `int16 values[5];` |
| Assignment | `total medalo total + 1;` |
| Conditional | `agar (condition) shro ... khatam warna shro ... khatam` |
| Loop | `jabtak (condition) shro ... khatam` |
| Break | `nikal;` (inside a loop) |
| Output | `likho(expression);` |
| Arithmetic | `+`, `-`, `*`, `/`, `%` |
| Comparison | `=`, `!=`, `<`, `>`, `<=`, `>=` |
| Logical | `aur` (and), `ya` (or), `nahi` (not) |
| Comment | `// comment` |

`medalo` is assignment; `=` is equality/comparison. Declarations are at the
top level, before use. Blocks contain statements. The current language has no
functions, user-defined scopes, input statement, strings, or external
libraries. See [doc/Grammar.md](doc/Grammar.md) for the grammar and semantic
rules.

## 3. Compiler pipeline

The stages run in order. Each stage has a defined input/output so it can be
inspected independently.

```text
source (.citu)
  -> lexer
  -> tokens
  -> parser
  -> AST
  -> semantic analyzer + symbol table
  -> typed AST
  -> code generator
  -> TAC
  -> optimizer
  -> optimized TAC
  -> executable generator
  -> relocatable object (.cobj)
  -> linker
  -> linked VM executable (.cxe)
  -> virtual machine
  -> program output
```

### Phase 1 — Lexical analysis

**Implementation:** `citu_compiler/lexer.py`

The lexer scans characters from left to right and groups them into tokens. A
token contains its type, source text (lexeme), line, and column. The keyword
table distinguishes reserved words such as `jabtak` from identifiers.
Whitespace and `//` comments are skipped. The lexer recognizes integer, real,
and one-character literals and checks multi-character operators such as `<=`,
`>=`, and `!=` before their single-character prefixes.

An unrecognized character or malformed character literal produces a
line/column diagnostic and stops compilation.

### Phase 2 — Parsing

**Implementation:** `citu_compiler/parser.py`

The parser consumes the token list and builds an AST. It uses recursive-descent
parsing: each grammar construct has a parsing method. Expression parsing is
split into precedence levels, so multiplication binds more tightly than
addition, comparisons bind less tightly than arithmetic, and `aur` and `ya`
have their own lower-precedence levels. Binary arithmetic/logical operators
are left-associative; a relational expression accepts one relational operator.

For example:

```citu
likho(1 + 2 * 3);
```

is parsed as `1 + (2 * 3)`, not `(1 + 2) * 3`. The AST stores node kinds,
source lines, operator/name text, optional type annotations, and child nodes.
Malformed syntax reports the expected token and its location.

### Phase 3 — Semantic analysis

**Implementation:** `citu_compiler/semantic.py`

The semantic analyzer walks the AST and builds a single global symbol table.
Each symbol records its name, type, scalar/array kind, array length, source
line, initialized flag, byte size, and sequential storage offset.

This phase checks that names are declared before use and not redeclared,
arrays are used with indexes, indexes are integer typed, array lengths are
positive, assignments are type-compatible, operators have valid operand
types, and `nikal` only occurs inside a loop. Integer values can be assigned
to `real`; implicit conversion from `real` to an integer type is rejected.
Expression nodes are annotated with their inferred type for later stages and
diagnostic output.

The byte offsets describe a simple educational symbol layout. They do not
represent addresses in a generated native machine executable.

### Phase 4 — Intermediate representation / code generation

**Implementation:** `citu_compiler/codegen.py`

The code generator translates the AST into readable three-address code.
Complex expressions are broken into small instructions that use compiler
temporaries such as `t1`. Control flow uses labels such as `L1`, conditional
branches (`ifFalse`), and jumps. Array loads/stores are represented explicitly.
The generator avoids choosing a temporary name already used by a source
variable.

For example, this source:

```citu
int32 i medalo 0;
i medalo i + 1;
likho(i);
```

produces TAC in this style:

```text
    i = 0
    t1 = i + 1
    i = t1
    print i
```

TAC is the boundary between the language front end and later backend stages.
It is simpler to optimize and lower than the AST.

### Phase 5 — Optimizer 1: constant folding and algebraic simplification

**Implementation:** `citu_compiler/optimizer.py`

The optimizer evaluates supported integer-only constant expressions at
compile time, for example `2 + 3` becomes `5`. It also applies safe identities
such as `x + 0 -> x`, `x * 1 -> x`, and `x / 1 -> x`. Integer division and
remainder follow truncation toward zero. Division by zero and values outside
the supported signed 32-bit folding range are not folded.

### Phase 6 — Optimizer 2: temporary copy propagation

**Implementation:** `citu_compiler/optimizer.py`

The optimizer tracks temporary copies (for example `t2 = t1`) and substitutes
the source where safe. It materializes pending aliases before control-flow
boundaries and before a source variable is overwritten, so a later read still
observes the value it had when the copy was made. Source variables that happen
to match the temporary naming pattern are not treated as compiler temporaries.

Both optimization passes are implemented in the same `TACOptimizer` class and
run sequentially over TAC. The original `.tac` output is preserved for
comparison with `.opt.tac`.

### Phase 7 — Executable/object generation

**Implementation:** `citu_compiler/executable.py`

The executable generator parses optimized TAC instructions into structured
JSON operations. The `.cobj` object includes instruction records and semantic
symbol metadata (type, scalar/array kind, and array size). Its format tag is
`citu-object-v1`. Labels remain symbolic in this relocatable object.

### Phase 8 — Linking

**Implementation:** `citu_compiler/linker.py`

The linker combines one or more `.cobj` files, checks their format, rejects
duplicate global variable names, gives labels and compiler temporaries unique
module-specific names, resolves jump labels to instruction positions, and
produces the linked `.cxe` JSON artifact. Linked programs execute in input
object order. The language currently has no imports or external function
symbols; linked source files therefore share one global namespace.

### Phase 9 — Execution

**Implementation:** `citu_compiler/runtime.py`

The VM reads the linked instruction and symbol records, initializes scalar
storage and arrays, then interprets instructions using a program counter.
It supports assignment, array access, arithmetic, comparisons, boolean
operators, printing, and jumps. It reports runtime errors such as division by
zero and array bounds errors. A step limit prevents an accidental infinite
loop from running forever.

The `.cxe` artifact is a portable JSON representation interpreted by this
Python VM. It is not machine code and is not launched directly by Windows.

## 4. Project structure

| Path | Purpose |
|---|---|
| `citu_compiler.py` | Python command-line entry point |
| `citu_compiler/model.py` | Token, AST, symbol, enum, and error data models |
| `citu_compiler/lexer.py` | Tokenization |
| `citu_compiler/parser.py` | Recursive-descent parser and AST construction |
| `citu_compiler/semantic.py` | Type checks, name checks, and symbol layout |
| `citu_compiler/codegen.py` | AST-to-TAC code generator |
| `citu_compiler/optimizer.py` | TAC simplification and copy propagation |
| `citu_compiler/executable.py` | TAC-to-object lowering |
| `citu_compiler/linker.py` | Object combination and relocation |
| `citu_compiler/runtime.py` | Linked executable virtual machine |
| `citu_compiler/formatting.py` | Token, AST, symbol, and TAC formatting helpers |
| `citu_compiler/pipeline.py` | Small helper to read a file, tokenize it, and parse it |
| `citu_compiler/cli.py` | Command-line options and orchestration of compiler phases |
| `test_citu_compiler.py` | Unit and end-to-end regression tests |
| `first_zero.citu` | Array search, conditional, and loop example |
| `sum_average.citu` | Loop, arithmetic, and real-number example |
| `even_count_grade.citu` | Modulo, logical condition, and character example |
| `doc/` | Grammar, examples, structures, formats, and usage documentation |

## 5. Commands and workflow

Run all commands from the repository root.

### Inspect an individual stage

```powershell
python citu_compiler.py first_zero.citu --tokens
python citu_compiler.py first_zero.citu --ast
python citu_compiler.py first_zero.citu --semantic
python citu_compiler.py first_zero.citu --codegen
python citu_compiler.py first_zero.citu --optimized
```

These print tokens, the parsed AST, the symbol table and typed AST, raw TAC,
and optimized TAC respectively. Compiler output modes are mutually exclusive.

### Generate intermediate files

```powershell
python citu_compiler.py first_zero.citu
```

This writes outputs beside the source:

| Extension | Content |
|---|---|
| `.tok` | Tokens with line and column locations |
| `.ast` | Parsed AST |
| `.sym` | Symbol table and storage layout |
| `.typed.ast` | AST with semantic expression type annotations |
| `.tac` | Unoptimized three-address code |
| `.opt.tac` | Optimized three-address code |

### Build, link, and execute

```powershell
# Compile a source into a relocatable object
python citu_compiler.py first_zero.citu --object

# Link one or more objects into a VM executable
python citu_compiler.py --link first_zero.cobj extra.cobj -o combined.cxe

# Run an existing VM executable
python citu_compiler.py combined.cxe --execute

# Or compile, save the executable, and run in one command
python citu_compiler.py first_zero.citu --run
```

`-o`/`--output` chooses the artifact path for `--object`, `--exe`, `--run`, or
`--link`. `--exe` compiles and links one source without running it. `--run`
also writes the executable, then interprets it.

For a multi-object demonstration, the files must not declare the same global
names. Both `first_zero.citu` and `sum_average.citu` declare `i`, so they are
not compatible as-is. Example with a distinct global name:

```powershell
python citu_compiler.py first_zero.citu --object
python -c "from pathlib import Path; Path('extra.citu').write_text('int32 extra medalo 7; likho(extra);', encoding='utf-8')"
python citu_compiler.py extra.citu --object
python citu_compiler.py --link first_zero.cobj extra.cobj -o combined.cxe
python citu_compiler.py combined.cxe --execute
```

Expected output:

```text
2
7
```

See [doc/Running_and_testing.md](doc/Running_and_testing.md) for a compact
command reference and additional workflow notes. See
[doc/Intermediate_formats.md](doc/Intermediate_formats.md) for details on
each generated representation.

## 6. Demo script for a viva

This sequence shows the pipeline from source to output without requiring an
external package:

```powershell
python --version
python -m unittest test_citu_compiler.py
python citu_compiler.py sum_average.citu --tokens
python citu_compiler.py sum_average.citu --semantic
python citu_compiler.py sum_average.citu --codegen
python citu_compiler.py sum_average.citu --optimized
python citu_compiler.py sum_average.citu --exe
python citu_compiler.py sum_average.cxe --execute
```

The final program output is:

```text
55
5.5
```

For a quick live demo, use `python citu_compiler.py first_zero.citu --run`;
explain how the array, loop, comparison, and `nikal` break lead to output `2`.

## 7. Viva questions and suggested answers

### What is the difference between a compiler and an interpreter here?

The project has both compiler stages and an interpreter backend. It compiles
source into intermediate representations and a linked `.cxe` instruction
format. The included Python VM then interprets that linked format. It does not
currently emit native machine instructions.

### What does the lexer do?

It converts characters into typed tokens with source locations, recognizes
keywords and operators, skips whitespace and `//` comments, and reports
invalid characters or malformed character literals.

### Why have a parser after the lexer?

Tokens describe individual words and punctuation; the parser checks whether
they form valid language constructs and builds a tree that represents their
structure and precedence.

### Why is the parser recursive descent?

The grammar is small and can be represented directly with one method per
construct or precedence level. This keeps the implementation readable and
makes syntax errors easier to locate.

### How is operator precedence implemented?

Expression parsing is layered: primary expressions feed unary expressions,
then multiplication, addition, relational comparisons, `aur`, and `ya`. A
higher-level method calls the tighter-binding method first.

### What is an AST, and why not generate code directly from tokens?

An AST represents the program's meaningful structure without irrelevant
punctuation. Semantic analysis and code generation can work on that structure
without repeating syntax recognition.

### What does semantic analysis check?

It checks declaration/use order, redeclarations, array use and index types,
operator operand types, assignment compatibility, and loop-only `nikal`. It
builds the symbol table and annotates expression nodes with types.

### What information is in the symbol table?

The table maps each declared name to its type, scalar/array kind, array size,
storage size, sequential offset, declaration line, and initialization state.

### What is three-address code?

It is a simple intermediate representation where an instruction generally
has one operation and a small number of operands. Complex expressions use
temporaries, which simplifies optimization and backend lowering.

### What are the two optimizer passes?

First, constant folding and algebraic simplification evaluate supported
integer expressions and identities. Second, temporary copy propagation
substitutes aliases and materializes them where necessary to preserve values
across reassignments and control-flow boundaries.

### Why preserve both `.tac` and `.opt.tac`?

It lets us inspect and compare the generated code before and after
optimization, making the optimizer's changes easy to demonstrate and test.

### What does the linker do if there are no functions?

It still combines relocatable objects, makes local labels and temporaries
unique, resolves symbolic jumps to instruction positions, and rejects
duplicate global names. Functions and external symbol resolution are not
implemented in this language yet.

### Why is `.cxe` not a Windows executable?

It is JSON data with a `citu-executable-v1` format tag. The Python virtual
machine reads and interprets its instructions. A native executable would need
a machine-code backend, platform ABI handling, and a native linker/runtime.

### How are errors handled?

Each phase raises a phase-specific error. The CLI reports lexical errors with
line and column, syntax errors with source location, and semantic/codegen,
link, or runtime errors with a diagnostic; failed compilation does not
silently continue to later phases.

### What is a good test strategy for this project?

Unit tests cover lexing, parsing, semantic rules, TAC generation, and
optimization. Backend tests cover object generation, relocation, error
handling, and execution. The sample programs provide end-to-end checks for
arrays, loops, arithmetic, logical operators, and output.

### What are the current limitations?

The language currently has one global namespace and no functions, nested
declaration scopes, strings, input, or native machine-code generation.
Integer constant folding is bounded to signed 32-bit results. The VM enforces
array bounds and has an instruction step limit. These choices keep the
compiler small and suitable for demonstrating core compiler phases.

## 8. Testing

Run the suite with:

```powershell
python -m unittest test_citu_compiler.py
```

Run the supplied examples end to end:

```powershell
python citu_compiler.py first_zero.citu --run
python citu_compiler.py sum_average.citu --run
python citu_compiler.py even_count_grade.citu --run
```

Expected outputs, in order:

```text
2
```

```text
55
5.5
```

```text
5
A
```

More language and file-format details are in [doc/Grammar.md](doc/Grammar.md),
[doc/Data_structures.md](doc/Data_structures.md),
[doc/Example_programs.md](doc/Example_programs.md), and
[doc/Intermediate_formats.md](doc/Intermediate_formats.md).
