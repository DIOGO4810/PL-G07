import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from parser.parser import parse_code
from lexer.lexer import lexer, reset_lexer_errors
from optimizer.dead_code_elimination import optimize_ast
from codegen.generator import CodeGenerator


class TestDCE(unittest.TestCase):
    """Dead Code Elimination tests."""

    def _compile_code(self, source):
        """Compile Fortran code and return generated VM code."""
        reset_lexer_errors()
        lexer.lineno = 1
        ast, errors = parse_code(source, lexer)
        
        if errors:
            self.fail(f"Parse errors: {errors}")
        
        ast = optimize_ast(ast)
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            output_path = f.name
        
        try:
            generator = CodeGenerator(output_path)
            generator.generate(ast)
            
            with open(output_path, "r") as f:
                return f.read()
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_dce_simple_unused_variable(self):
        """Remove assignment to unused variable."""
        code = (
            "PROGRAM Test\n"
            "INTEGER x, y\n"
            "x = 5\n"
            "y = 10\n"
            "PRINT *, y\n"
            "END\n"
        )
        output = self._compile_code(code)
        
        # x = 5 (PUSHI 5, STOREG 0) should be removed
        self.assertNotIn("PUSHI 5\nSTOREG 0", output)
        self.assertIn("PUSHI 10", output)
        self.assertIn("WRITEI", output)

    def test_dce_used_variable_preserved(self):
        """Preserve assignment to used variable."""
        code = (
            "PROGRAM Test\n"
            "INTEGER x, y\n"
            "x = 5\n"
            "y = x + 10\n"
            "PRINT *, y\n"
            "END\n"
        )
        output = self._compile_code(code)
        
        # Both assignments should be preserved
        self.assertIn("PUSHI 5", output)
        self.assertIn("PUSHI 10", output)
        self.assertIn("ADD", output)

    def test_dce_in_if_block(self):
        """Remove dead assignment inside if block."""
        code = (
            "PROGRAM Test\n"
            "INTEGER a, b, c\n"
            "a = 10\n"
            "b = 20\n"
            "IF (a .LT. b) THEN\n"
            "  c = a + b\n"
            "  a = 100\n"
            "ENDIF\n"
            "PRINT *, c\n"
            "END\n"
        )
        output = self._compile_code(code)
        
        # a = 100 should be removed (a is not read after)
        lines = output.strip().split('\n')
        pushi_100_indices = [i for i, line in enumerate(lines) if line == "PUSHI 100"]
        self.assertEqual(len(pushi_100_indices), 0, "PUSHI 100 should be removed")

    def test_dce_in_do_loop(self):
        """Remove dead assignment inside do loop."""
        code = (
            "PROGRAM Test\n"
            "INTEGER i, sum, unused\n"
            "sum = 0\n"
            "DO 10 i = 1, 5\n"
            "  sum = sum + i\n"
            "  unused = i * 2\n"
            "10 CONTINUE\n"
            "PRINT *, sum\n"
            "END\n"
        )
        output = self._compile_code(code)
        
        # unused = i * 2 should be removed completely
        lines = output.strip().split('\n')
        
        # Count PUSHI before MUL (should be for loop iterations, not for unused)
        # The key test: no "PUSHI 2" followed by "MUL" for the unused calculation
        has_unused_mul = False
        for i in range(len(lines) - 1):
            if "PUSHI 2" in lines[i] and "MUL" in lines[i + 1]:
                has_unused_mul = True
                break
        
        self.assertFalse(has_unused_mul, "unused = i * 2 should be completely removed")

    def test_dce_multiple_assignments(self):
        """Remove unused intermediate assignments."""
        code = (
            "PROGRAM Test\n"
            "INTEGER a, b, c\n"
            "a = 5\n"
            "a = 10\n"
            "b = a\n"
            "PRINT *, b\n"
            "END\n"
        )
        output = self._compile_code(code)
        
        # First a = 5 should be removed (overwritten)
        # Second a = 10 should be preserved (read in b = a)
        lines = output.strip().split('\n')
        pushi_5_count = len([line for line in lines if line == "PUSHI 5"])
        pushi_10_count = len([line for line in lines if line == "PUSHI 10"])
        
        # Only one PUSHI 10 should exist, and no PUSHI 5
        self.assertEqual(pushi_5_count, 0)
        self.assertGreater(pushi_10_count, 0)


if __name__ == "__main__":
    unittest.main()
