import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from main import compile_source
from lexer.lexer import lexer, reset_lexer_errors


class TestFortranCompiler(unittest.TestCase):
    # Extrai tipos de token para validar o lexer.
    def _token_types(self, source):
        reset_lexer_errors()
        lexer.lineno = 1
        lexer.input(source)
        return [tok.type for tok in lexer]

    # Compila fonte e retorna lista de erros.
    def _errors(self, source):
        _, errors = compile_source(source)
        return errors

    # Caso válido: hello world.
    def test_valid_hello_world(self):
        code = "PROGRAM HELLO\nPRINT *, 'Ola, Mundo!'\nEND\n"
        self.assertEqual(self._errors(code), [])

    # Caso válido: declarações + expressões.
    def test_valid_declarations_and_expressions(self):
        code = (
            "PROGRAM X\n"
            "INTEGER A, B\n"
            "REAL R\n"
            "LOGICAL L\n"
            "A = 2\n"
            "B = A + 3\n"
            "R = B / 2.0\n"
            "L = A .LT. B\n"
            "END\n"
        )
        self.assertEqual(self._errors(code), [])

    # Caso válido: IF/ELSE.
    def test_valid_if_else(self):
        code = (
            "PROGRAM C\n"
            "INTEGER A, B\n"
            "LOGICAL L\n"
            "A = 1\n"
            "B = 2\n"
            "L = A .LT. B\n"
            "IF (L) THEN\n"
            "PRINT *, 'OK'\n"
            "ELSE\n"
            "PRINT *, 'NO'\n"
            "ENDIF\n"
            "END\n"
        )
        self.assertEqual(self._errors(code), [])

    # Caso válido: DO com label e CONTINUE.
    def test_valid_do_loop(self):
        code = (
            "PROGRAM LOOP\n"
            "INTEGER I, S\n"
            "S = 0\n"
            "DO 10 I = 1, 5\n"
            "S = S + I\n"
            "10 CONTINUE\n"
            "END\n"
        )
        self.assertEqual(self._errors(code), [])

    # Caso válido: array simples.
    def test_valid_simple_array(self):
        code = (
            "PROGRAM ARR\n"
            "INTEGER A(5), I, S\n"
            "I = 1\n"
            "A(I) = 3\n"
            "S = A(I)\n"
            "END\n"
        )
        self.assertEqual(self._errors(code), [])

    # Caso válido: function básica.
    def test_valid_function(self):
        code = (
            "PROGRAM MAIN\n"
            "INTEGER X, Y\n"
            "X = 2\n"
            "Y = INC(X)\n"
            "END\n"
            "INTEGER FUNCTION INC(N)\n"
            "INTEGER N\n"
            "INC = N + 1\n"
            "RETURN\n"
            "END\n"
        )
        self.assertEqual(self._errors(code), [])

    # Caso inválido: variável sem declaração.
    def test_invalid_undeclared_variable(self):
        code = "PROGRAM BAD\nX = 1\nEND\n"
        errors = self._errors(code)
        self.assertTrue(any("Variável não declarada" in e for e in errors))

    # Caso inválido: tipo incompatível.
    def test_invalid_type_mismatch(self):
        code = "PROGRAM BAD\nINTEGER A\nLOGICAL L\nA = L\nEND\n"
        errors = self._errors(code)
        self.assertTrue(any("Tipo incompatível em atribuição" in e for e in errors))

    # Caso inválido: label inexistente.
    def test_invalid_missing_label(self):
        code = "PROGRAM BAD\nGOTO 99\nEND\n"
        errors = self._errors(code)
        self.assertTrue(any("label inexistente" in e for e in errors))

    # Caso inválido: DO sem CONTINUE correto.
    def test_invalid_do_without_continue(self):
        code = (
            "PROGRAM BAD\n"
            "INTEGER I\n"
            "DO 20 I = 1, 3\n"
            "I = I + 1\n"
            "10 CONTINUE\n"
            "END\n"
        )
        errors = self._errors(code)
        self.assertTrue(any("DO com label 20 sem CONTINUE" in e for e in errors))

    # Caso inválido: redeclaração.
    def test_invalid_redeclaration(self):
        code = "PROGRAM BAD\nINTEGER A\nREAL A\nEND\n"
        errors = self._errors(code)
        self.assertTrue(any("Redeclaração inválida" in e for e in errors))

    # Caso inválido: número errado de argumentos.
    def test_invalid_wrong_arg_count(self):
        code = (
            "PROGRAM MAIN\n"
            "INTEGER X\n"
            "X = F(1, 2)\n"
            "END\n"
            "INTEGER FUNCTION F(A)\n"
            "INTEGER A\n"
            "F = A\n"
            "RETURN\n"
            "END\n"
        )
        errors = self._errors(code)
        self.assertTrue(any("Número de argumentos inválido" in e for e in errors))

    # Caso inválido: erro sintático.
    def test_invalid_syntax(self):
        code = "PROGRAM BAD\nINTEGER A\nA =\nEND\n"
        errors = self._errors(code)
        self.assertTrue(any("Erro sintático" in e for e in errors))

    # Confirma que NEWLINE é emitido pelo lexer.
    def test_lexer_emits_newline(self):
        types = self._token_types("PROGRAM A\nEND\n")
        self.assertIn("NEWLINE", types)


if __name__ == "__main__":
    unittest.main()
