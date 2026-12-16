# 4. Intermediate File Formats

Each stage writes a plain-text file: `prog.citu` -> `prog.tok` -> `prog.ast` -> `prog.sym` -> `prog.tac` -> `prog.opt.tac`.

Input used in all examples below:
```
int32 i medalo 0;
jabtak (i < 3) shro
    i medalo i + 1;
khatam
```

## 4.1 Lexer output: `.tok`
One token per line: `line  column  TOKEN_TYPE  lexeme`. Ends with `EOF`.
```
1  1   KW_INT32    int32
1  7   IDENT       i
1  9   KW_MEDALO   medalo
1  16  INT_LIT     0
1  17  SEMI        ;
2  1   KW_JABTAK   jabtak
2  8   LPAREN      (
2  9   IDENT       i
2  11  LT          <
2  13  INT_LIT     3
2  14  RPAREN      )
2  16  KW_SHRO     shro
3  5   IDENT       i
3  7   KW_MEDALO   medalo
3  14  IDENT       i
3  16  PLUS        +
3  18  INT_LIT     1
3  19  SEMI        ;
4  1   KW_KHATAM   khatam
5  1   EOF
```
Lexical errors: `line  column  ERROR  message` (pipeline stops).

## 4.2 Parser output: `.ast`
One node per line, 2 spaces of indentation per depth level: `Kind [text] @line`.
```
Program
  VarDecl i : int32 @1
    IntLit 0 @1
  While @2
    BinaryOp < @2
      Var i @2
      IntLit 3 @2
    Block @2
      Assign @3
        Var i @3
        BinaryOp + @3
          Var i @3
          IntLit 1 @3
```
Syntax errors go to stderr: `line:col: expected X, found Y`.

## 4.3 Semantic output: `.sym` and annotated `.ast`
Symbol table, tab-separated:
```
# name  type   kind    size  offset  line
i       int32  scalar  4     0       1
```
Annotated AST = 4.2 with a type suffix on expressions, e.g. `BinaryOp + : int32 @3`.

## 4.4 Intermediate code: `.tac`
One instruction per line; labels end with `:`.
```
    i = 0
L1:
    t1 = i < 3
    ifFalse t1 goto L2
    t2 = i + 1
    i = t2
    goto L1
L2:
```
Other forms: `x = a[i]`, `a[i] = x`, `print x`, `goto L3` (break jumps to the loop exit label).
Equality is rendered as `==` in TAC so it is distinct from assignment.

## 4.5 Optimized intermediate code: `.opt.tac`
The optimized file retains the TAC instruction format and applies local integer
constant folding, basic algebraic identities, and temporary copy propagation.
Copies are materialized at variable reassignments and control-flow boundaries
to preserve values. The unoptimized `.tac` remains available for comparison.
For example:
```
    t1 = 2 + 3
    t2 = t1 * 1
    print t2
```
becomes:
```
    print 5
```

## 4.6 Relocatable object: `.cobj`
`--object` lowers optimized TAC to JSON instructions and includes the semantic
symbol metadata needed by the runtime. Labels remain symbolic so they can be
relocated by the linker. The format identifier is `citu-object-v1`.

## 4.7 Linked executable: `.cxe`
`--exe` or `--link` produces a JSON executable with format identifier
`citu-executable-v1`. The linker combines object instructions, makes labels
unique, relocates compiler temporaries, resolves jumps to instruction
positions, and rejects duplicate global symbols or unresolved labels.

The `.cxe` format targets the included Citu virtual machine, not a native
operating-system executable. Run it with
`python citu_compiler.py program.cxe --execute`, or build and execute directly
with `python citu_compiler.py program.citu --run`. See
[Running_and_testing.md](Running_and_testing.md) for all user-facing commands
and expected example output.
