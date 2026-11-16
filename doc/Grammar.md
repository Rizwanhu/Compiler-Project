# 2. Citu Language Grammar



## 2.1 Lexical rules

```
WHITESPACE : [ \t\r\n]+                 (skipped)
COMMENT    : '//' [^\n]*                (skipped) (proposed)
IDENT      : [A-Za-z_][A-Za-z0-9_]*     (not a keyword)
INT_LIT    : [0-9]+
REAL_LIT   : [0-9]+ '.' [0-9]+
CHAR_LIT   : '\'' (any single character) '\''
```

| Category | Keywords |
|---|---|
| Types | int16 int32 uint16 uint32 real char |
| Control | jabtak (while), agar (if), warna (else, proposed), nikal (break) |
| Block | shro (begin), khatam (end) |
| Assignment | medalo |
| I/O | likho (print, proposed) |
| Logic (proposed) | aur (and), ya (or), nahi (not) |

Operators: `+ - * / %`  `= != < > <= >=`  `( ) [ ] ;`
`=` is equality inside conditions; assignment is `medalo`.
Longest match: `<=`, `>=`, `!=` win over `<`, `>`.

## 2.2 Syntax rules (EBNF)

```
program      = { declaration | statement } EOF ;
declaration  = type IDENT [ '[' INT_LIT ']' ] [ 'medalo' expression ] ';' ;
type         = 'int16' | 'int32' | 'uint16' | 'uint32' | 'real' | 'char' ;

statement    = assignment | if_stmt | while_stmt | break_stmt | print_stmt ;
assignment   = lvalue 'medalo' expression ';' ;
lvalue       = IDENT [ '[' expression ']' ] ;
if_stmt      = 'agar' '(' expression ')' block [ 'warna' block ] ;
while_stmt   = 'jabtak' '(' expression ')' block ;
block        = 'shro' { statement } 'khatam' ;
break_stmt   = 'nikal' ';' ;
print_stmt   = 'likho' '(' expression ')' ';' ;

expression   = or_expr ;
or_expr      = and_expr { 'ya' and_expr } ;
and_expr     = rel_expr { 'aur' rel_expr } ;
rel_expr     = add_expr [ relop add_expr ] ;
relop        = '=' | '!=' | '<' | '>' | '<=' | '>=' ;
add_expr     = mul_expr { ( '+' | '-' ) mul_expr } ;
mul_expr     = unary_expr { ( '*' | '/' | '%' ) unary_expr } ;
unary_expr   = ( '-' | 'nahi' ) unary_expr | primary ;
primary      = INT_LIT | REAL_LIT | CHAR_LIT
             | IDENT [ '[' expression ']' ]
             | '(' expression ')' ;
```

Precedence (high to low): unary; `* / %`; `+ -`; relational; `aur`; `ya`. Binary operators are left-associative.

## 2.3 Semantic rules

- Declarations are top-level only, before first use; no redeclaration.
- `nikal` is legal only inside `jabtak`.
- Integer to `real` is implicit; `real` to integer is an error.
- Array indexes are integers; array size is a positive integer literal.
- Integer `/` is integer division; if either operand is `real` the result is `real`.
- A condition is true when non-zero; relational/logical operators yield 0 or 1.
- Unsigned types must not be assigned a negative constant.
