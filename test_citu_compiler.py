import unittest
from pathlib import Path

from citu_compiler import Lexer, Parser, CituLexError, CituSyntaxError, TokenType


class LexerTests(unittest.TestCase):
    def test_tokens_and_longest_match(self):
        tokens = Lexer("int32 x medalo 12; jabtak (x <= 20) shro khatam").tokenize()
        types = [token.type for token in tokens]
        self.assertIn(TokenType.KW_INT32, types)
        self.assertIn(TokenType.KW_MEDALO, types)
        self.assertIn(TokenType.KW_JABTAK, types)
        self.assertIn(TokenType.LE, types)
        self.assertEqual(types[-1], TokenType.EOF)

    def test_comment_real_and_char(self):
        tokens = Lexer("// comment\nreal r medalo 3.5; char c medalo 'A';").tokenize()
        types = [token.type for token in tokens]
        self.assertIn(TokenType.REAL_LIT, types)
        self.assertIn(TokenType.CHAR_LIT, types)
        self.assertEqual(tokens[0].line, 2)

    def test_lex_error(self):
        with self.assertRaises(CituLexError):
            Lexer("@").tokenize()


class ParserTests(unittest.TestCase):
    def test_all_examples_parse(self):
        for name in ("first_zero.citu", "sum_average.citu", "even_count_grade.citu"):
            source = Path(name).read_text(encoding="utf-8")
            ast = Parser(Lexer(source).tokenize()).parse()
            self.assertEqual(ast.kind.value, "Program")

    def test_operator_precedence(self):
        ast = Parser(Lexer("likho(1 + 2 * 3);").tokenize()).parse()
        print_node = ast.children[0]
        expr = print_node.children[0]
        self.assertEqual(expr.text, "+")
        self.assertEqual(expr.children[1].text, "*")

    def test_break_outside_loop_rejected(self):
        with self.assertRaises(CituSyntaxError):
            Parser(Lexer("nikal;").tokenize()).parse()


if __name__ == "__main__":
    unittest.main()
