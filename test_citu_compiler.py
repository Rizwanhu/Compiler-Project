import unittest
from pathlib import Path

from citu_compiler import (
    CituLexError,
    CituSemanticError,
    CituSyntaxError,
    Lexer,
    Parser,
    SemanticAnalyzer,
    TokenType,
)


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


class SemanticAnalyzerTests(unittest.TestCase):
    def analyze_source(self, source):
        ast = Parser(Lexer(source).tokenize()).parse()
        return ast, SemanticAnalyzer().analyze(ast)

    def test_examples_are_semantically_valid(self):
        for name in ("first_zero.citu", "sum_average.citu", "even_count_grade.citu"):
            source = Path(name).read_text(encoding="utf-8")
            ast = Parser(Lexer(source).tokenize()).parse()
            symbols = SemanticAnalyzer().analyze(ast)
            self.assertTrue(symbols)

    def test_symbol_layout_and_expression_types(self):
        ast, symbols = self.analyze_source(
            "int16 a[3];\nint32 total;\nreal avg;\n"
            "total medalo 4;\navg medalo total / 2.0;\n"
        )
        self.assertEqual((symbols["a"].offset, symbols["a"].size_bytes), (0, 6))
        self.assertEqual((symbols["total"].offset, symbols["total"].size_bytes), (6, 4))
        self.assertEqual((symbols["avg"].offset, symbols["avg"].size_bytes), (10, 4))
        division = ast.children[-1].children[1]
        self.assertEqual(division.data_type, "real")

    def test_rejects_undeclared_name_and_redeclaration(self):
        with self.assertRaisesRegex(CituSemanticError, "used before it is declared"):
            self.analyze_source("value medalo 1;")
        with self.assertRaisesRegex(CituSemanticError, "already declared"):
            self.analyze_source("int32 value; int16 value;")

    def test_rejects_real_to_integer_and_negative_unsigned(self):
        with self.assertRaisesRegex(CituSemanticError, "cannot assign 'real' to 'int32'"):
            self.analyze_source("int32 value; value medalo 1.5;")
        with self.assertRaisesRegex(CituSemanticError, "negative constant"):
            self.analyze_source("uint16 value medalo -1;")
        with self.assertRaisesRegex(CituSemanticError, "negative constant"):
            self.analyze_source("uint16 value medalo 2 - 3;")

    def test_rejects_non_integer_array_index_and_zero_size(self):
        with self.assertRaisesRegex(CituSemanticError, "index .* must be an integer"):
            self.analyze_source("int32 values[2]; values[1.5] medalo 0;")
        with self.assertRaisesRegex(CituSemanticError, "positive size"):
            self.analyze_source("int32 values[0];")


if __name__ == "__main__":
    unittest.main()
