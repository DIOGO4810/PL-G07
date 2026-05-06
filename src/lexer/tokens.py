# Palavras-chave da linguagem
reserved = {
    'PROGRAM'   : 'PROGRAM',
    'END'       : 'END',
    'INTEGER'   : 'INTEGER_DECL',
    'REAL'      : 'REAL_DECL',
    'LOGICAL'   : 'LOGICAL_DECL',
    'IF'        : 'IF',
    'THEN'      : 'THEN',
    'ELSE'      : 'ELSE',
    'ENDIF'     : 'ENDIF',
    'DO'        : 'DO',
    'CONTINUE'  : 'CONTINUE',
    'GOTO'      : 'GOTO',
    'PRINT'     : 'PRINT',
    'READ'      : 'READ',
    'FUNCTION'  : 'FUNCTION',
    'RETURN'    : 'RETURN',
    'SUBROUTINE': 'SUBROUTINE',
    'CALL'      : 'CALL',
    
}

# Lista completa de tokens
tokens = [
    # Identificadores e literais
    'ID',
    'INTEGER',
    'REAL',
    'STRING',

    # Operadores aritméticos
    'POWER',     # **

    # Operadores relacionais
    'EQ',        # .EQ.
    'NE',        # .NE.
    'LT',        # .LT.
    'LE',        # .LE.
    'GT',        # .GT.
    'GE',        # .GE.

    # Operadores lógicos
    'AND',       # .AND.
    'OR',        # .OR.
    'NOT',       # .NOT.

    # Booleanos
    'TRUE',      # .TRUE.
    'FALSE',     # .FALSE.

    # Estrutura
    'NEWLINE',

] + list(reserved.values())

# Literais de um só carácter para simplificar a gramática.
literals = ['+', '-', '*', '/', '=', '(', ')', ',']
