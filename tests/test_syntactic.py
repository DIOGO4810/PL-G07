import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from parser.parser import parse_code
from lexer.lexer import lexer, reset_lexer_errors


class TestSyntactic(unittest.TestCase):
    """Parser tests for syntactic correctness of Fortran 77 programs."""

    def _parse(self, source):
        """Helper to parse source and return (ast, errors)."""
        reset_lexer_errors()
        lexer.lineno = 1
        return parse_code(source, lexer)

    def _parse_file(self, filename):
        """Helper to parse a file and return (ast, errors)."""
        fpath = Path(__file__).parent / "programs" / filename
        source = fpath.read_text(encoding="utf-8")
        reset_lexer_errors()
        lexer.lineno = 1
        return parse_code(source, lexer)

    # --- File parsing tests ---

    def test_parse_teste1(self):
        """teste1.f77: Simple PROGRAM with PRINT."""
        ast, errors = self._parse_file("teste1.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_parse_teste2(self):
        """teste2.f77: Declarations and DO loop."""
        ast, errors = self._parse_file("teste2.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_parse_teste3(self):
        """teste3.f77: IF/ELSE logic with MOD."""
        ast, errors = self._parse_file("teste3.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_parse_teste4(self):
        """teste4.f77: Arrays."""
        ast, errors = self._parse_file("teste4.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_parse_teste5(self):
        """teste5.f77: FUNCTION and CALL."""
        ast, errors = self._parse_file("teste5.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    # --- Valid syntactic cases ---

    def test_valid_if_else(self):
        """IF block with ELSE."""
        code = (
            "PROGRAM IfBlock\n"
            "INTEGER :: x\n"
            "x = 5\n"
            "IF (x .GT. 0) THEN\n"
            "  PRINT *, 'Positive'\n"
            "ELSE\n"
            "  PRINT *, 'Non-positive'\n"
            "ENDIF\n"
            "END\n"
        )
        ast, errors = self._parse(code)
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_valid_nested_if(self):
        """Nested IF statements."""
        code = (
            "PROGRAM Nested\n"
            "INTEGER :: a, b\n"
            "a = 10\n"
            "b = 20\n"
            "IF (a .LT. b) THEN\n"
            "  IF (a .GT. 0) THEN\n"
            "    PRINT *, 'nested'\n"
            "  ENDIF\n"
            "ENDIF\n"
            "END\n"
        )
        ast, errors = self._parse(code)
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    # --- Invalid syntactic cases ---

    def test_invalid_missing_end(self):
        """Missing END statement."""
        code = (
            "PROGRAM NoEnd\n"
            "INTEGER :: x\n"
            "x = 1\n"
        )
        ast, errors = self._parse(code)
        self.assertTrue(len(errors) > 0)

    def test_invalid_bad_declaration(self):
        """Invalid declaration syntax."""
        code = (
            "PROGRAM BadDecl\n"
            "INTEGER x y\n"
            "END\n"
        )
        ast, errors = self._parse(code)
        self.assertTrue(len(errors) > 0)

    def test_invalid_unclosed_paren(self):
        """Unclosed parenthesis."""
        code = (
            "PROGRAM UncloseParens\n"
            "INTEGER :: x\n"
            "x = (1 + 2\n"
            "END\n"
        )
        ast, errors = self._parse(code)
        self.assertTrue(len(errors) > 0)


if __name__ == "__main__":
    unittest.main()
