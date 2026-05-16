import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from parser.parser import parse_code
from lexer.lexer import lexer, reset_lexer_errors
from semantic.analyzer import SemanticAnalyzer


class TestSemantic(unittest.TestCase):
    """Semantic analyzer tests for Fortran 77 programs."""

    def _parse_and_analyze(self, source):
        """Helper to parse and analyze source, return (ast, errors)."""
        reset_lexer_errors()
        lexer.lineno = 1
        ast, parse_errors = parse_code(source, lexer)
        if parse_errors:
            return ast, parse_errors
        
        analyzer = SemanticAnalyzer()
        semantic_errors = analyzer.analyze(ast)
        return ast, semantic_errors

    def _analyze_file(self, filename):
        """Helper to analyze a file, return (ast, errors)."""
        fpath = Path(__file__).parent / "programs" / filename
        source = fpath.read_text(encoding="utf-8")
        return self._parse_and_analyze(source)

    # --- File tests ---

    def test_semantic_teste1(self):
        """teste1.f77: Simple PROGRAM."""
        ast, errors = self._analyze_file("teste1.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_semantic_teste2(self):
        """teste2.f77: Declarations and DO loop."""
        ast, errors = self._analyze_file("teste2.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_semantic_teste3(self):
        """teste3.f77: Logical operations."""
        ast, errors = self._analyze_file("teste3.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_semantic_teste4(self):
        """teste4.f77: Arrays."""
        ast, errors = self._analyze_file("teste4.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    def test_semantic_teste5(self):
        """teste5.f77: Function calls."""
        ast, errors = self._analyze_file("teste5.f77")
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    # --- Valid semantic cases ---

    def test_valid_type_conversion(self):
        """Type conversion in assignment."""
        code = (
            "PROGRAM TypeConv\n"
            "INTEGER :: i\n"
            "REAL :: r\n"
            "i = 42\n"
            "r = i\n"
            "i = r\n"
            "END\n"
        )
        ast, errors = self._parse_and_analyze(code)
        self.assertIsNotNone(ast)
        self.assertEqual(len(errors), 0)

    # --- Invalid semantic cases ---

    def test_invalid_redeclaration(self):
        """Redeclaration of variable."""
        code = (
            "PROGRAM Redecl\n"
            "INTEGER :: x\n"
            "REAL :: x\n"
            "END\n"
        )
        ast, errors = self._parse_and_analyze(code)
        self.assertTrue(len(errors) > 0)

    def test_invalid_undefined_variable(self):
        """Use of undefined variable."""
        code = (
            "PROGRAM Undefined\n"
            "INTEGER :: x\n"
            "x = y + 1\n"
            "END\n"
        )
        ast, errors = self._parse_and_analyze(code)
        self.assertTrue(len(errors) > 0)


if __name__ == "__main__":
    unittest.main()
