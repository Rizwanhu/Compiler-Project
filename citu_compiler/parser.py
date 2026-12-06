from __future__ import annotations

from typing import Iterable, Optional

from .lexer import Lexer
from .model import ASTNode, CituSyntaxError, NodeKind, Token, TokenType, TYPE_TOKENS


class Parser:
    def __init__(self, tokens: Iterable[Token]):
        self.tokens = list(tokens)
        self.index = 0
        self.loop_depth = 0

    def _current(self) -> Token:
        return self.tokens[self.index]

    def _match(self, *types: TokenType) -> Optional[Token]:
        if self._current().type in types:
            token = self._current()
            self.index += 1
            return token
        return None

    def _expect(self, token_type: TokenType, description: str) -> Token:
        token = self._current()
        if token.type != token_type:
            raise CituSyntaxError(
                token.line, token.column,
                f"expected {description}, found {token.lexeme or token.type.value}",
            )
        self.index += 1
        return token

    def parse(self) -> ASTNode:
        children: list[ASTNode] = []
        while self._current().type != TokenType.EOF:
            if self._current().type in TYPE_TOKENS:
                children.append(self._declaration())
            else:
                children.append(self._statement())
        first = self.tokens[0] if self.tokens else Token(TokenType.EOF, "", 1, 1)
        return ASTNode(NodeKind.PROGRAM, first.line, children=children)

    def _declaration(self) -> ASTNode:
        type_token = self._expect_type()
        name = self._expect(TokenType.IDENT, "identifier")
        node = ASTNode(NodeKind.VAR_DECL, name.line, name.lexeme)
        node.data_type = type_token.lexeme

        if self._match(TokenType.LBRACKET):
            size = self._expect(TokenType.INT_LIT, "array size")
            node.text = f"{name.lexeme}[{size.lexeme}]"
            self._expect(TokenType.RBRACKET, "']'")

        if self._match(TokenType.KW_MEDALO):
            node.children.append(self._expression())
        self._expect(TokenType.SEMI, "';'")
        return node

    def _expect_type(self) -> Token:
        token = self._current()
        if token.type not in TYPE_TOKENS:
            raise CituSyntaxError(token.line, token.column, "expected type, found " + (token.lexeme or token.type.value))
        self.index += 1
        return token

    def _statement(self) -> ASTNode:
        token = self._current()
        if token.type == TokenType.IDENT:
            name = self._expect(TokenType.IDENT, "identifier")
            lvalue = ASTNode(NodeKind.VAR, name.line, name.lexeme)
            if self._match(TokenType.LBRACKET):
                index = self._expression()
                self._expect(TokenType.RBRACKET, "']'")
                lvalue = ASTNode(NodeKind.INDEX, name.line, name.lexeme, children=[index])
            self._expect(TokenType.KW_MEDALO, "'medalo'")
            expr = self._expression()
            self._expect(TokenType.SEMI, "';'")
            return ASTNode(NodeKind.ASSIGN, name.line, children=[lvalue, expr])

        if self._match(TokenType.KW_AGAR):
            line = token.line
            self._expect(TokenType.LPAREN, "'('")
            condition = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            then_block = self._block()
            node = ASTNode(NodeKind.IF, line, children=[condition, then_block])
            if self._match(TokenType.KW_WARNA):
                node.children.append(self._block())
            return node

        if self._match(TokenType.KW_JABTAK):
            line = token.line
            self._expect(TokenType.LPAREN, "'('")
            condition = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            self.loop_depth += 1
            body = self._block()
            self.loop_depth -= 1
            return ASTNode(NodeKind.WHILE, line, children=[condition, body])

        if self._match(TokenType.KW_NIKAL):
            line = token.line
            if self.loop_depth == 0:
                raise CituSyntaxError(line, token.column, "'nikal' used outside 'jabtak'")
            self._expect(TokenType.SEMI, "';'")
            return ASTNode(NodeKind.BREAK, line)

        if self._match(TokenType.KW_LIKHO):
            line = token.line
            self._expect(TokenType.LPAREN, "'('")
            expr = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            self._expect(TokenType.SEMI, "';'")
            return ASTNode(NodeKind.PRINT, line, children=[expr])

        raise CituSyntaxError(token.line, token.column, "expected statement, found " + (token.lexeme or token.type.value))

    def _block(self) -> ASTNode:
        first = self._expect(TokenType.KW_SHRO, "'shro'")
        children: list[ASTNode] = []
        while self._current().type not in (TokenType.KW_KHATAM, TokenType.EOF):
            children.append(self._statement())
        self._expect(TokenType.KW_KHATAM, "'khatam'")
        return ASTNode(NodeKind.BLOCK, first.line, children=children)

    def _expression(self) -> ASTNode:
        return self._or_expression()

    def _or_expression(self) -> ASTNode:
        node = self._and_expression()
        while self._match(TokenType.KW_YA):
            right = self._and_expression()
            node = ASTNode(NodeKind.BINARY_OP, node.line, "ya", children=[node, right])
        return node

    def _and_expression(self) -> ASTNode:
        node = self._rel_expression()
        while self._match(TokenType.KW_AUR):
            right = self._rel_expression()
            node = ASTNode(NodeKind.BINARY_OP, node.line, "aur", children=[node, right])
        return node

    def _rel_expression(self) -> ASTNode:
        node = self._add_expression()
        relops = (TokenType.EQ, TokenType.NE, TokenType.LT, TokenType.GT, TokenType.LE, TokenType.GE)
        if self._current().type in relops:
            op = self._current()
            self.index += 1
            right = self._add_expression()
            node = ASTNode(NodeKind.BINARY_OP, op.line, op.lexeme, children=[node, right])
        return node

    def _add_expression(self) -> ASTNode:
        node = self._mul_expression()
        while self._current().type in (TokenType.PLUS, TokenType.MINUS):
            op = self._current()
            self.index += 1
            right = self._mul_expression()
            node = ASTNode(NodeKind.BINARY_OP, op.line, op.lexeme, children=[node, right])
        return node

    def _mul_expression(self) -> ASTNode:
        node = self._unary_expression()
        while self._current().type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self._current()
            self.index += 1
            right = self._unary_expression()
            node = ASTNode(NodeKind.BINARY_OP, op.line, op.lexeme, children=[node, right])
        return node

    def _unary_expression(self) -> ASTNode:
        if self._current().type in (TokenType.MINUS, TokenType.KW_NAHI):
            op = self._current()
            self.index += 1
            return ASTNode(NodeKind.UNARY_OP, op.line, op.lexeme, children=[self._unary_expression()])
        return self._primary()

    def _primary(self) -> ASTNode:
        token = self._current()
        if token.type == TokenType.INT_LIT:
            self.index += 1
            return ASTNode(NodeKind.INT_LIT, token.line, token.lexeme)
        if token.type == TokenType.REAL_LIT:
            self.index += 1
            return ASTNode(NodeKind.REAL_LIT, token.line, token.lexeme)
        if token.type == TokenType.CHAR_LIT:
            self.index += 1
            return ASTNode(NodeKind.CHAR_LIT, token.line, token.lexeme)
        if token.type == TokenType.IDENT:
            self.index += 1
            if self._match(TokenType.LBRACKET):
                index = self._expression()
                self._expect(TokenType.RBRACKET, "']'")
                return ASTNode(NodeKind.INDEX, token.line, token.lexeme, children=[index])
            return ASTNode(NodeKind.VAR, token.line, token.lexeme)
        if self._match(TokenType.LPAREN):
            expr = self._expression()
            self._expect(TokenType.RPAREN, "')'")
            return expr
        raise CituSyntaxError(token.line, token.column, "expected expression, found " + (token.lexeme or token.type.value))


def parse(source_or_tokens) -> ASTNode:
    if isinstance(source_or_tokens, str):
        tokens = Lexer(source_or_tokens).tokenize()
    else:
        tokens = source_or_tokens
    return Parser(tokens).parse()
