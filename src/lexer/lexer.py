import ply.lex as lex
from .tokens import tokens, reserved



# NOTA: 
# nao é supportado a continuacao de linha com &
#exemplo do que não é suportado
# RESULT = VALOR1 + &
#          VALOR2
# aqui o lexer vai emitir um newline e o parser vai partir
# VER SE É PARA SUPORTAR OU NAO

# --- Operadores com pontos ---
def t_TRUE(t):
    r'\.TRUE\.'
    t.value = True
    return t

def t_FALSE(t):
    r'\.FALSE\.'
    t.value = False
    return t

def t_EQ(t):
    r'\.EQ\.'
    return t

def t_NE(t):
    r'\.NE\.'
    return t

def t_LE(t):
    r'\.LE\.'
    return t

def t_LT(t):
    r'\.LT\.'
    return t

def t_GE(t):
    r'\.GE\.'
    return t

def t_GT(t):
    r'\.GT\.'
    return t

def t_AND(t):
    r'\.AND\.'
    return t

def t_OR(t):
    r'\.OR\.'
    return t

def t_NOT(t):
    r'\.NOT\.'
    return t

# --- Potência ANTES da multiplicação ---
def t_POWER(t):
    r'\*\*'
    return t

# --- Números ---
def t_REAL(t):
    r'\d+\.\d*'
    t.value = float(t.value)
    return t

def t_INTEGER(t):
    r'\d+'
    t.value = int(t.value)
    return t

# --- Strings --- suporta plicas ou aspas
def t_STRING(t):
    r"'[^']*'|\"[^\"]*\""
    t.value = t.value[1:-1]
    return t

# --- Identificadores e palavras-chave ---
def t_ID(t):
    r'[A-Za-z][A-Za-z0-9]*'
    t.type = reserved.get(t.value.upper(), 'ID')
    t.value = t.value.upper()
    return t

# --- Newlines ---
def t_NEWLINE(t):
    r'\n+'
    t.lexer.lineno += len(t.value)
   

# --- Comentários (ignorar) ---
def t_COMMENT(t):
    r'!.*'
    pass

# --- Regras simples ---
t_PLUS   = r'\+'
t_MINUS  = r'-'
t_TIMES  = r'\*'
t_DIVIDE = r'/'
t_EQUALS = r'='
t_LPAREN = r'\('
t_RPAREN = r'\)'
t_COMMA  = r','

# Ignora espaços e tabs
t_ignore = ' \t'

# Erro
def t_error(t):
    print(f"Carácter ilegal '{t.value[0]}' na linha {t.lexer.lineno}")
    t.lexer.skip(1)

lexer = lex.lex()



