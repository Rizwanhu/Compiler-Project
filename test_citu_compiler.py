import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory

from citu_compiler import (
    CodeGenerator,
    CituExecutionError,
    CituLinkError,
    CituLexError,
    CituSemanticError,
    CituSyntaxError,
    execute,
    format_tac,
    generate_object,
    Lexer,
    link_objects,
    Parser,
    SemanticAnalyzer,
    TACOptimizer,
    TokenType,
    main,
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


class CodeGeneratorTests(unittest.TestCase):
    def generate_source(self, source):
        ast = Parser(Lexer(source).tokenize()).parse()
        SemanticAnalyzer().analyze(ast)
        return format_tac(CodeGenerator().generate(ast))

    def test_while_loop_generates_documented_three_address_code(self):
        tac = self.generate_source(
            "int32 i medalo 0;\n"
            "jabtak (i < 3) shro\n"
            "    i medalo i + 1;\n"
            "khatam\n"
        )
        self.assertEqual(
            tac,
            "    i = 0\n"
            "L1:\n"
            "    t1 = i < 3\n"
            "    ifFalse t1 goto L2\n"
            "    t2 = i + 1\n"
            "    i = t2\n"
            "    goto L1\n"
            "L2:",
        )

    def test_array_load_store_and_break_target_loop_exit(self):
        tac = self.generate_source(
            "int32 values[2]; int32 i medalo 0;\n"
            "jabtak (i < 2) shro\n"
            "    agar (values[i] = 0) shro\n"
            "        values[i] medalo i;\n"
            "        nikal;\n"
            "    khatam\n"
            "    i medalo i + 1;\n"
            "khatam\n"
        )
        self.assertIn("    t2 = values[i]", tac)
        self.assertIn("    t3 = t2 == 0", tac)
        self.assertIn("    values[i] = i", tac)
        self.assertIn("    goto L2", tac)
        self.assertTrue(tac.endswith("L2:"))

    def test_if_else_branches_have_distinct_targets(self):
        tac = self.generate_source(
            "int32 value medalo 1;\n"
            "agar (value = 1) shro\n"
            "    value medalo 2;\n"
            "khatam warna shro\n"
            "    value medalo 3;\n"
            "khatam\n"
        )
        self.assertEqual(
            tac,
            "    value = 1\n"
            "    t1 = value == 1\n"
            "    ifFalse t1 goto L1\n"
            "    value = 2\n"
            "    goto L2\n"
            "L1:\n"
            "    value = 3\n"
            "L2:",
        )

    def test_temporary_names_do_not_collide_with_source_variables(self):
        tac = self.generate_source("int32 t1; likho(1 + 2);")
        self.assertIn("    t2 = 1 + 2", tac)


class TACOptimizerTests(unittest.TestCase):
    def optimize(self, *instructions):
        return TACOptimizer().optimize(list(instructions))

    def test_constant_folding_algebra_and_temporary_copy_propagation(self):
        optimized = self.optimize(
            "    t1 = 2 + 3",
            "    t2 = t1 * 1",
            "    answer = t2",
            "    print answer",
        )
        self.assertEqual(optimized, ["    answer = 5", "    print answer"])

    def test_integer_division_and_remainder_truncate_toward_zero(self):
        optimized = self.optimize(
            "    t1 = NEG 7",
            "    t2 = t1 / 3",
            "    t3 = t1 % 3",
            "    print t2",
            "    print t3",
        )
        self.assertEqual(optimized, ["    print -2", "    print -1"])

    def test_copy_propagation_preserves_value_when_variable_is_reassigned(self):
        optimized = self.optimize(
            "    t1 = value",
            "    t2 = t1",
            "    value = 2",
            "    print t2",
        )
        self.assertEqual(
            optimized,
            [
                "    t1 = value",
                "    t2 = value",
                "    value = 2",
                "    print t2",
            ],
        )

    def test_aliases_are_materialized_before_control_flow(self):
        optimized = self.optimize(
            "    t1 = 1 + 2",
            "    ifFalse t1 goto L1",
            "    print t1",
            "L1:",
            "    print t1",
        )
        self.assertEqual(
            optimized,
            [
                "    t1 = 3",
                "    ifFalse t1 goto L1",
                "    print t1",
                "L1:",
                "    print t1",
            ],
        )


class ExecutableTests(unittest.TestCase):
    @staticmethod
    def compile_object(source):
        ast = Parser(Lexer(source).tokenize()).parse()
        symbols = SemanticAnalyzer().analyze(ast)
        instructions = CodeGenerator().generate(ast)
        optimized = TACOptimizer(symbols).optimize(instructions)
        return generate_object(optimized, symbols)

    def test_array_loop_generates_and_runs_linked_executable(self):
        with open("first_zero.citu", encoding="utf-8") as source_file:
            obj = self.compile_object(source_file.read())
        executable = link_objects([obj])
        output = []

        execute(executable, output.append)

        self.assertEqual(output, ["2"])

    def test_linker_relocates_labels_and_temporaries_between_objects(self):
        first = self.compile_object(
            "int32 first medalo 0;\n"
            "jabtak (first < 2) shro\n"
            "    first medalo first + 1;\n"
            "khatam\n"
            "likho(first);\n"
        )
        second = self.compile_object(
            "int32 second medalo 0;\n"
            "jabtak (second < 3) shro\n"
            "    second medalo second + 1;\n"
            "khatam\n"
            "likho(second);\n"
        )
        output = []

        execute(link_objects([first, second]), output.append)

        self.assertEqual(output, ["2", "3"])

    def test_linker_rejects_duplicate_global_symbols(self):
        first = self.compile_object("int32 value medalo 1;")
        second = self.compile_object("int32 value medalo 2;")
        with self.assertRaisesRegex(CituLinkError, "duplicate symbol 'value'"):
            link_objects([first, second])
        with self.assertRaisesRegex(CituLinkError, "not a JSON object"):
            link_objects([[]])

    def test_runtime_reports_array_bounds_and_division_errors(self):
        out_of_bounds = self.compile_object(
            "int32 values[1]; likho(values[1]);"
        )
        with self.assertRaisesRegex(CituExecutionError, "out of bounds"):
            execute(link_objects([out_of_bounds]), lambda _value: None)

        divide_by_zero = self.compile_object("likho(1 / 0);")
        with self.assertRaisesRegex(CituExecutionError, "division by zero"):
            execute(link_objects([divide_by_zero]), lambda _value: None)
        with self.assertRaisesRegex(CituExecutionError, "not a JSON object"):
            execute([], lambda _value: None)

    def test_runtime_handles_real_unary_and_character_values(self):
        obj = self.compile_object(
            "real measurement medalo -1.5;\n"
            "char letter medalo 'A';\n"
            "likho(measurement);\n"
            "likho(letter);\n"
        )
        output = []

        execute(link_objects([obj]), output.append)

        self.assertEqual(output, ["-1.5", "A"])

    def test_cli_writes_and_runs_executable_artifact(self):
        with TemporaryDirectory() as directory:
            source_path = Path(directory) / "sample.citu"
            executable_path = Path(directory) / "sample.cxe"
            source_path.write_text("likho(2 + 3);", encoding="utf-8")
            captured = StringIO()
            with redirect_stdout(captured):
                status = main([str(source_path), "--exe"])
            self.assertEqual(status, 0)
            self.assertTrue(executable_path.is_file())

            captured = StringIO()
            with redirect_stdout(captured):
                status = main([str(executable_path), "--execute"])
            self.assertEqual(status, 0)
            self.assertEqual(captured.getvalue(), "5\n")


if __name__ == "__main__":
    unittest.main()
