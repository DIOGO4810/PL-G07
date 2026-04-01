import sys
sys.path.insert(0, '../src')  

from lexer.lexer import lexer

#with open('programs/teste1.f77', 'r') as f:
#with open('programs/teste2.f77', 'r') as f:
#with open('programs/teste3.f77', 'r') as f:
#with open('programs/teste4.f77', 'r') as f:
# with open('programs/teste5.f77', 'r') as f:
#     code = f.read()

#teste minusculas
# code = """
# program hello
# integer n
# n = 42
# end
# """

# teste aspas
# code = """
# PROGRAM TESTE
# PRINT *, "Ola, Mundo!"
# END
# """

#teste numeros reais
# code = """
# PROGRAM TESTE
# REAL X
# X = 3.14
# END
# """

#teste potencias
# code = """
# PROGRAM TESTE
# INTEGER X
# X = 2**8
# X = 2*8
# END
# """


# code = """
# PROGRAM TESTE
# INTEGER A, B
# IF (A.EQ.B) THEN
# ENDIF
# END
# """


# code = """
# PROGRAM TESTE


# INTEGER N

# N = 1

# END
# """



# code = """
# PROGRAM TESTE
# INTEGER N
# ! isto e um comentario
# N = 42
# ! outro comentario
# END
# """



# code = """
# PROGRAM TESTE
# INTEGER RESULTADO
# RESULTADO = 42
# END
# """


# code = """
# PROGRAM TESTE
# REAL X
# X = 3.
# END
# """



code = """
PROGRAM TESTE
INTEGER DOING, ENDIF2, GOTO10
END
"""

lexer.input(code)

for tok in lexer:
    print(tok)