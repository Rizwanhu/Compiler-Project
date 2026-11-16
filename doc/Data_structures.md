# 3. Data Structures

## 3.1 Token and token list
```
Token { type: TokenType, lexeme: string, line: int, column: int }
TokenList = dynamic array of Token   // ends with EOF
```
Keyword table: hash map string -> TokenType (e.g. jabtak -> KW_JABTAK).

## 3.2 Symbol table
Hash map name -> Symbol (single global scope; use a stack of maps if scopes are added).
```
Symbol {
  name: string
  type: INT16 | INT32 | UINT16 | UINT32 | REAL | CHAR
  kind: SCALAR | ARRAY
  arraySize: int      // 0 for scalars
  offset: int
  sizeBytes: int      // 2, 4, 2, 4, 4, 1 (times arraySize for arrays)
  line: int
  initialised: bool
}
```
Operations: `insert(name, symbol)` fails on redeclaration; `lookup(name)` returns null if undeclared.

## 3.3 AST (parse tree)
```
ASTNode { kind: NodeKind, line: int, type: DataType, text: string, children: list<ASTNode> }
```
| NodeKind | Children | text |
|---|---|---|
| Program | declarations and statements | |
| VarDecl | [init expr] optional | name, type, size |
| Assign | [lvalue, expr] | |
| If | [cond, thenBlock, elseBlock?] | |
| While | [cond, body] | |
| Block | statements | |
| Break | none | |
| Print | [expr] | |
| BinaryOp | [left, right] | operator |
| UnaryOp | [operand] | operator |
| Index | [indexExpr] | array name |
| Var | none | name |
| IntLit / RealLit / CharLit | none | value |

## 3.4 Intermediate code (three-address code)
```
Quad { op, arg1, arg2, result }
op = ADD SUB MUL DIV MOD LT GT LE GE EQ NEQ AND OR NOT NEG COPY
     LOAD_IDX STORE_IDX LABEL JUMP JUMP_IF_FALSE PRINT
IRProgram = dynamic array of Quad
```
Temporaries `t1, t2, ...`; labels `L1, L2, ...`. A stack of (continueLabel, breakLabel) pairs handles `nikal`.
