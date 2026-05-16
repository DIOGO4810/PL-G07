import sys
import unittest
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from main import main as compile_program
from parser.parser import parse_code
from lexer.lexer import lexer, reset_lexer_errors
from codegen.generator import CodeGenerator


# Reference outputs for each test program
EXPECTED_TESTE1 = """START
PUSHS "Ola, Mundo!"
WRITES
WRITELN
STOP
"""

EXPECTED_TESTE2 = """START
PUSHS "Introduza um numero inteiro positivo:"
WRITES
WRITELN
READ
ATOI
STOREG 0
PUSHI 1
STOREG 2
PUSHI 1
STOREG 1
DOLOOP1:
PUSHG 1
PUSHG 0
INFEQ
JZ DOEND2
PUSHG 2
PUSHG 1
MUL
STOREG 2
PUSHG 1
PUSHI 1
ADD
STOREG 1
JUMP DOLOOP1
DOEND2:
PUSHS "Fatorial de "
WRITES
PUSHG 0
WRITEI
PUSHS ": "
WRITES
PUSHG 2
WRITEI
WRITELN
STOP
"""

EXPECTED_TESTE3 = """START
PUSHS "Introduza um numero inteiro positivo:"
WRITES
WRITELN
READ
ATOI
STOREG 0
PUSHI 1
STOREG 2
PUSHI 2
STOREG 1
LABEL20:
PUSHG 1
PUSHG 0
PUSHI 2
DIV
INFEQ
PUSHG 2
AND
JZ IFELSE1
PUSHG 0
PUSHG 1
MOD
PUSHI 0
EQUAL
JZ IFELSE3
PUSHI 0
STOREG 2
JUMP IFEND4
IFELSE3:
IFEND4:
PUSHG 1
PUSHI 1
ADD
STOREG 1
JUMP LABEL20
JUMP IFEND2
IFELSE1:
IFEND2:
PUSHG 2
JZ IFELSE5
PUSHG 0
WRITEI
PUSHS " e um numero primo"
WRITES
WRITELN
JUMP IFEND6
IFELSE5:
PUSHG 0
WRITEI
PUSHS " nao e um numero primo"
WRITES
WRITELN
IFEND6:
STOP
"""

EXPECTED_TESTE4 = """START
PUSHI 5
ALLOCN
STOREG 0
PUSHI 0
STOREG 2
PUSHS "Introduza 5 numeros inteiros:"
WRITES
WRITELN
PUSHI 1
STOREG 1
DOLOOP1:
PUSHG 1
PUSHI 5
INFEQ
JZ DOEND2
PUSHG 0
PUSHG 1
PUSHI 1
SUB  // converter de 1-indexed para 0-indexed
READ
ATOI
STOREN
PUSHG 2
PUSHG 0
PUSHG 1
PUSHI 1
SUB  // converter de 1-indexed para 0-indexed
LOADN
ADD
STOREG 2
PUSHG 1
PUSHI 1
ADD
STOREG 1
JUMP DOLOOP1
DOEND2:
PUSHS "A soma dos numeros e: "
WRITES
PUSHG 2
WRITEI
WRITELN
STOP
"""

EXPECTED_TESTE5 = """START
PUSHS "INTRODUZA UM NUMERO DECIMAL INTEIRO:"
WRITES
WRITELN
READ
ATOI
STOREG 0
PUSHI 2
STOREG 1
DOLOOP2:
PUSHG 1
PUSHI 9
INFEQ
JZ DOEND3
PUSHI 0  // allocate return value slot
PUSHG 0
PUSHG 1
PUSHA FUNCCONVRT1  // push function address
CALL  // stack: [retval_slot, arg1, arg2, ...]; FP = after args
POP 6  // remove 2 args + 4 locals, retval_slot stays on top
STOREG 2
PUSHS "BASE "
WRITES
PUSHG 1
WRITEI
PUSHS ": "
WRITES
PUSHG 2
WRITEI
WRITELN
PUSHG 1
PUSHI 1
ADD
STOREG 1
JUMP DOLOOP2
DOEND3:
STOP
FUNCCONVRT1:  // function CONVRT with 2 arguments
PUSHN 4  // allocate space for 4 local variables
PUSHI 0
STOREL 3
PUSHI 1
STOREL 2
PUSHL -2
STOREL 0
LABEL20:
PUSHL 0
PUSHI 0
SUP
JZ IFELSE4
PUSHL 0
PUSHL -1
MOD
STOREL 1
PUSHL 3
PUSHL 1
PUSHL 2
MUL
ADD
STOREL 3
PUSHL 0
PUSHL -1
DIV
STOREL 0
PUSHL 2
PUSHI 10
MUL
STOREL 2
JUMP LABEL20
JUMP IFEND5
IFELSE4:
IFEND5:
PUSHL 3
STOREL -3  // store return value in slot -(argc+1) = -3
RETURN
"""


class TestCodegen(unittest.TestCase):
    """Code generation tests for Fortran 77 programs."""

    def _compile_file(self, filename):
        """Helper to compile a file and return generated code."""
        fpath = Path(__file__).parent / "programs" / filename
        source = fpath.read_text(encoding="utf-8")
        
        reset_lexer_errors()
        lexer.lineno = 1
        ast, parse_errors = parse_code(source, lexer)
        
        if parse_errors:
            self.fail(f"Parse errors: {parse_errors}")
        
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
            output_path = f.name
        
        try:
            generator = CodeGenerator(output_path)
            generator.generate(ast)
            
            with open(output_path, "r") as f:
                return f.read()
        finally:
            Path(output_path).unlink(missing_ok=True)

    def test_codegen_teste1(self):
        """teste1.f77 generates correct VM code."""
        output = self._compile_file("teste1.f77")
        self.assertEqual(output.strip(), EXPECTED_TESTE1.strip())

    def test_codegen_teste2(self):
        """teste2.f77 generates correct VM code."""
        output = self._compile_file("teste2.f77")
        self.assertEqual(output.strip(), EXPECTED_TESTE2.strip())

    def test_codegen_teste3(self):
        """teste3.f77 generates correct VM code."""
        output = self._compile_file("teste3.f77")
        self.assertEqual(output.strip(), EXPECTED_TESTE3.strip())

    def test_codegen_teste4(self):
        """teste4.f77 generates correct VM code."""
        output = self._compile_file("teste4.f77")
        self.assertEqual(output.strip(), EXPECTED_TESTE4.strip())

    def test_codegen_teste5(self):
        """teste5.f77 generates correct VM code."""
        output = self._compile_file("teste5.f77")
        self.assertEqual(output.strip(), EXPECTED_TESTE5.strip())


if __name__ == "__main__":
    unittest.main()
