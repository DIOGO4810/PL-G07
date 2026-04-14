import ply.yacc as yacc
from lexer.tokens import tokens

# -------------------------
# PROGRAMA
# -------------------------

def p_program(p):
    '''program : program unit
               | unit'''
    if len(p) == 3:
        p[0] = p[1] + [p[2]]
    else:
        p[0] = [p[1]]

def p_unit_program(p):
    'unit : PROGRAM ID statements END'
    p[0] = ('program', p[2], p[3])




def p_statements_multi(p):
    'statements : statements statement'
    p[0] = p[1] + [p[2]]

def p_statements_single(p):
    'statements : statement'
    p[0] = [p[1]]
    
def p_statement_return(p):
    'statement : RETURN'
    p[0] = ('return',)
    
def p_statement_decl(p):
    '''statement : INTEGER_DECL var_list
                 | REAL_DECL var_list
                 | LOGICAL_DECL var_list'''
    p[0] = ('decl', p.slice[1].type, p[2])



def p_var_list(p):
    '''var_list : var_list COMMA var_decl
                | var_decl'''

def p_var_decl_id(p):
    'var_decl : ID'
    p[0] = ('var', p[1])

def p_var_decl_array(p):
    'var_decl : ID LPAREN expression RPAREN'
    p[0] = ('array_decl', p[1], p[3])

# -------------------------
# READ/PRINT
# -------------------------
def p_statement_print(p):
    'statement : PRINT TIMES COMMA expr_list'
    p[0] = ('print', p[4])

def p_statement_read(p):
    'statement : READ TIMES COMMA expr_list'
    p[0] = ('read', p[4])

def p_expr_list(p):
    '''expr_list : expr_list COMMA expression
                 | expression'''
    if len(p) == 4:
        p[0] = p[1] + [p[3]]
    else:
        p[0] = [p[1]]

# -------------------------
# IF
# -------------------------
def p_statement_if_block_no_else(p):
    'statement : IF LPAREN expression RPAREN THEN statements ENDIF'
    p[0] = ('if', p[3], p[6])

def p_statement_if_block(p):
    '''statement : IF LPAREN expression RPAREN THEN statements ELSE statements ENDIF'''
    p[0] = ('if_else', p[3], p[6], p[8])


def p_statement_if_simple(p):
    'statement : IF LPAREN expression RPAREN statement'
    p[0] = ('if_simple', p[3], p[5])

def p_statements_empty(p):
    'statements : empty'
    p[0] = []

# -------------------------
# DO
# -------------------------
def p_statement_do(p):
    'statement : DO INTEGER ID EQUALS expression COMMA expression'
    p[0] = ('do', p[2], p[3], p[5], p[7])

# -------------------------
# GOTO
# -------------------------

def p_statement_goto(p):
    'statement : GOTO INTEGER'
    p[0] = ('goto', p[2])

# -------------------------
# CONTINUE
# -------------------------
def p_statement_continue(p):
    'statement : CONTINUE'
    p[0] = ('continue',)



# -------------------------
# ATRIBUIÇÃO
# -------------------------
def p_statement_assign(p):
    'statement : location EQUALS expression'
    p[0] = ('assign', p[1], p[3])


def p_unit_function(p):
    'unit : INTEGER_DECL FUNCTION ID LPAREN param_list RPAREN statements END'
    p[0] = ('function', 'INTEGER', p[3], p[5], p[7])

def p_param_list(p):
    '''param_list : param_list COMMA ID
                  | ID
                  | empty'''
    if len(p) == 4:
        p[0] = p[1] + [p[3]]
    elif len(p) == 2 and p[1] is not None:
        p[0] = [p[1]]
    else:
        p[0] = []

# -------------------------
# VAZIO
# -------------------------
def p_empty(p):
    'empty :'
    pass

# -------------------------
# EXPRESSÕES
# -------------------------
def p_expression_or(p):
    'expression : expression OR and_expr'
    p[0] = ('or', p[1], p[3])

def p_expression_base(p):
    'expression : and_expr'
    p[0] = p[1]

def p_and(p):
    'and_expr : and_expr AND rel_expr'
    p[0] = ('and', p[1], p[3])

def p_and_base(p):
    'and_expr : rel_expr'
    p[0] = p[1]

def p_rel(p):
    '''rel_expr : rel_expr LT add_expr
                | rel_expr LE add_expr
                | rel_expr GT add_expr
                | rel_expr GE add_expr
                | rel_expr EQ add_expr
                | rel_expr NE add_expr'''
    p[0] = ('relop', p[2], p[1], p[3])

def p_rel_base(p):
    'rel_expr : add_expr'
    p[0] = p[1]

def p_add(p):
    '''add_expr : add_expr PLUS term
                | add_expr MINUS term'''
    p[0] = ('add', p[2], p[1], p[3])

def p_add_base(p):
    'add_expr : term'
    p[0] = p[1]

def p_term(p):
    '''term : term TIMES factor
            | term DIVIDE factor
        '''
    p[0] = ('mul', p[2], p[1], p[3])

def p_term_base(p):
    'term : factor'
    p[0] = p[1]

def p_power(p):
    'factor : factor POWER factor'
    p[0] = ('pow', p[1], p[3])

def p_factor_not(p):
    'factor : NOT factor'
    p[0] = ('not', p[2])

def p_factor_group(p):
    'factor : LPAREN expression RPAREN'
    p[0] = p[2]

def p_factor_number(p):
    '''factor : INTEGER
              | REAL'''
    p[0] = ('num', p[1])



def p_factor_id(p):
    'factor : ID'
    p[0] = ('var', p[1])

def p_factor_func_call(p):
    'factor : ID LPAREN expr_list RPAREN'
    p[0] = ('call', p[1], p[3])


def p_factor_bool(p):
    '''factor : TRUE
              | FALSE'''
    p[0] = ('bool', p[1])

def p_factor_string(p):
    'factor : STRING'
    p[0] = ('string', p[1])

# -------------------------
# ARRAYS
# -------------------------

def p_location_array(p):
    'location : ID LPAREN expression RPAREN'
    p[0] = ('array', p[1], p[3])

def p_location_id(p):
    'location : ID'
    p[0] = ('var', p[1])

# -------------------------
# ERRO
# -------------------------

def p_error(p):
    if p:
        print(f"Erro sintático perto de '{p.value}'")
    else:
        print("Erro sintático no fim do ficheiro")

# BUILD
parser = yacc.yacc()