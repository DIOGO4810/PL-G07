import ply.yacc as yacc

from lexer.tokens import literals, tokens
# from semantic.helpers import get_expr_type, is_assignable

parser_errors = []


def reset_parser_errors():
    parser_errors.clear()


def node(kind, line, **kwargs):
    data = {"type": kind, "line": line}
    data.update(kwargs)
    return data


# PROGRAMA
def p_program(p):
    "program : extra_possible_new_lines units extra_possible_new_lines"
    p[0] = node("program", 1, units=p[2])


def p_extra_possible_new_lines(p):
    """extra_possible_new_lines : extra_possible_new_lines NEWLINE
                                | NEWLINE
                                | empty"""
    p[0] = None


def p_units_multi(p):
    "units : units unit"
    p[0] = p[1] + [p[2]]


def p_units_single(p):
    "units : unit"
    p[0] = [p[1]]


def p_unit_program(p):
    "unit : PROGRAM ID NEWLINE statement_block END extra_possible_new_lines"
    p[0] = node("program_unit", p.lineno(1), name=p[2], body=p[4])


def p_unit_function(p):
    "unit : decl_type FUNCTION ID '(' param_list ')' NEWLINE statement_block END extra_possible_new_lines"
    p[0] = node(
        "function_unit",
        p.lineno(2),
        return_type=p[1],
        name=p[3],
        params=p[5],
        body=p[8],
    )


def p_unit_subroutine(p):
    "unit : SUBROUTINE ID '(' param_list ')' NEWLINE statement_block END extra_possible_new_lines"
    p[0] = node(
        "subroutine_unit",
        p.lineno(1),
        name=p[2],
        params=p[4],
        body=p[7],
    )

# STATEMENTS
def p_statement_block_multi(p):
    "statement_block : statement_block statement_line"
    p[0] = p[1] + ([p[2]] if p[2] is not None else [])


def p_statement_block_empty(p):
    "statement_block : empty"
    p[0] = []


def p_statement_line(p):
    "statement_line : optional_label statement NEWLINE"
    stmt = p[2]
    if p[1] is not None:
        stmt["label"] = p[1]
    p[0] = stmt


def p_statement_line_blank(p):
    "statement_line : NEWLINE"
    p[0] = None


def p_optional_label(p):
    """optional_label : INTEGER
                      | empty"""
    p[0] = p[1]


def p_statement_call(p):
    "statement : CALL ID '(' expr_list ')'"
    p[0] = node("call_stmt", p.lineno(1), name=p[2], args=p[4])



def p_statement_return(p):
    "statement : RETURN"
    p[0] = node("return", p.lineno(1))


def p_location_list_multi(p):
    "location_list : location_list ',' location"
    p[0] = p[1] + [p[3]]


def p_location_list_single(p):
    "location_list : location"
    p[0] = [p[1]]



# DECLARATIONS
def p_statement_decl(p):
    "statement : decl_type var_list"
    decl_type = p[1]
    for var_decl in p[2]:
        var_name = var_decl["name"]
        if var_name in parser.symbols:
            parser.semantic_errors.append(f"[linha {var_decl['line']}] Redeclaração de '{var_name}'")
        else:
            parser.symbols[var_name] = {"type": decl_type, "line": var_decl["line"]}
    p[0] = node("declaration", p.lineno(1), decl_type=decl_type, vars=p[2])


def p_decl_type(p):
    """decl_type : INTEGER_DECL
                 | REAL_DECL
                 | LOGICAL_DECL"""
    p[0] = p.slice[1].type


def p_var_list(p):
    """var_list : var_list ',' var_decl
                | var_decl
    """
    if(len(p) == 4):
        p[0] = p[1] + [p[3]]
    else: 
        p[0] = [p[1]]


def p_var_decl_id(p):
    "var_decl : ID"
    p[0] = node("var_decl", p.lineno(1), name=p[1], array_size=None)


def p_var_decl_array(p):
    "var_decl : ID '(' expression ')'"
    p[0] = node("var_decl", p.lineno(1), name=p[1], array_size=p[3])


# READ/PRINT
def p_statement_print(p):
    "statement : PRINT '*' ',' expr_list"
    p[0] = node("print", p.lineno(1), items=p[4])


def p_statement_read(p):
    "statement : READ '*' ',' location_list"
    p[0] = node("read", p.lineno(1), targets=p[4])


def p_expr_list(p):
    '''expr_list : expr_list ',' expression
                 | expression'''
    if len(p) == 4:
        p[0] = p[1] + [p[3]]
    else:
        p[0] = [p[1]]

# IF'S
def p_statement_logical_if(p):
    "statement : logical_if"
    p[0] = p[1]


def p_statement_block_if(p):
    "statement : block_if"
    p[0] = p[1]


def p_logical_if(p):
    "logical_if : IF '(' expression ')' statement"
    p[0] = node("logical_if", p.lineno(1), condition=p[3], then_stmt=p[5])


def p_block_if(p):
    "block_if : IF '(' expression ')' THEN NEWLINE statement_block optional_else ENDIF"
    p[0] = node("if_block", p.lineno(1), condition=p[3], then_body=p[7], else_body=p[8])


def p_optional_else(p):
    """optional_else : ELSE NEWLINE statement_block
                     | empty"""
    p[0] = p[3] if len(p) == 4 else None


# DO
def p_statement_do(p):
    "statement : DO INTEGER ID '=' expression ',' expression optional_step"
    p[0] = node(
        "do",
        p.lineno(1),
        target_label=p[2],
        control_var=p[3],
        start=p[5],
        end=p[7],
        step=p[8],
    )


def p_optional_step(p):
    """optional_step : ',' expression
                     | empty"""
    p[0] = p[2] if len(p) == 3 else None


# GOTO
def p_statement_goto(p):
    "statement : GOTO INTEGER"
    p[0] = node("goto", p.lineno(1), label_ref=p[2])


# CONTINUE
def p_statement_continue(p):
    "statement : CONTINUE"
    p[0] = node("continue", p.lineno(1))


# ATRIBUIÇÃO / SUBROUTINES
def p_statement_assign(p):
    "statement : location '=' expression"
    
    target = p[1]
    value = p[3]
    p[0] = node("assignment", p.lineno(2), target=target, value=value)


def p_param_list(p):
    '''param_list : param_list ',' ID
                  | ID
                  | empty'''
    if len(p) == 4:
        p[0] = p[1] + [p[3]]
    elif len(p) == 2 and p[1] is not None:
        p[0] = [p[1]]
    else:
        p[0] = []




# EXPRESSÕES
def p_expression_or(p):
    "expression : expression OR and_expr"
    p[0] = node("binary_op", p.lineno(2), op="OR", left=p[1], right=p[3])


def p_expression_base(p):
    "expression : and_expr"
    p[0] = p[1]


def p_and(p):
    "and_expr : and_expr AND rel_expr"
    p[0] = node("binary_op", p.lineno(2), op="AND", left=p[1], right=p[3])


def p_and_base(p):
    "and_expr : rel_expr"
    p[0] = p[1]


def p_rel(p):
    """rel_expr : rel_expr LT add_expr
                | rel_expr LE add_expr
                | rel_expr GT add_expr
                | rel_expr GE add_expr
                | rel_expr EQ add_expr
                | rel_expr NE add_expr"""
    p[0] = node("binary_op", p.lineno(2), op=p.slice[2].type, left=p[1], right=p[3])


def p_rel_base(p):
    "rel_expr : add_expr"
    p[0] = p[1]


def p_add(p):
    """add_expr : add_expr '+' term
                | add_expr '-' term"""
    literal_to_name = {"+": "PLUS", "-": "MINUS"}
    p[0] = node("binary_op", p.lineno(2), op=literal_to_name[p[2]], left=p[1], right=p[3])


def p_add_base(p):
    "add_expr : term"
    p[0] = p[1]


def p_term(p):
    """term : term '*' pow_expr
            | term '/' pow_expr"""
    literal_to_name = {"*": "TIMES", "/": "DIVIDE"}
    p[0] = node("binary_op", p.lineno(2), op=literal_to_name[p[2]], left=p[1], right=p[3])


def p_term_base(p):
    "term : pow_expr"
    p[0] = p[1]


def p_power(p):
    "pow_expr : unary_expr POWER pow_expr"
    p[0] = node("binary_op", p.lineno(2), op="POWER", left=p[1], right=p[3])


def p_pow_base(p):
    "pow_expr : unary_expr"
    p[0] = p[1]


def p_unary_not(p):
    "unary_expr : NOT unary_expr"
    p[0] = node("unary_op", p.lineno(1), op="NOT", operand=p[2])


def p_unary_minus(p):
    "unary_expr : '-' unary_expr"
    p[0] = node("unary_op", p.lineno(1), op="UMINUS", operand=p[2])


def p_unary_primary(p):
    "unary_expr : primary"
    p[0] = p[1]


def p_primary_group(p):
    "primary : '(' expression ')'"
    p[0] = p[2]


def p_primary_number(p):
    """primary : INTEGER 
               | REAL"""
    if p.slice[1].type == 'INTEGER':
        p[0] = node("integer", p.lineno(1), value=p[1])
    else:
        p[0] = node("real", p.lineno(1), value=p[1])


def p_primary_id(p):
    "primary : ID"
    p[0] = node("var_ref", p.lineno(1), name=p[1])


def p_primary_func_call(p):
    "primary : ID '(' expr_list ')'"
    p[0] = node("indexed_or_call", p.lineno(1), name=p[1], args=p[3])



def p_primary_bool(p):
    """primary : TRUE
               | FALSE"""
    p[0] = node("logical", p.lineno(1), value=p[1])


def p_primary_string(p):
    "primary : STRING"
    p[0] = node("string", p.lineno(1), value=p[1])




# ARRAYS
def p_location_array(p):
    "location : ID '(' expression ')'"
    p[0] = node("array_ref", p.lineno(1), name=p[1], index=p[3])


def p_location_id(p):
    "location : ID"
    p[0] = node("var_ref", p.lineno(1), name=p[1])





# HELPERS / ERRORS
def p_empty(p):
    "empty :"
    p[0] = None


def p_error(p):
    if p:
        parser_errors.append(f"Erro sintático na linha {p.lineno}: token '{p.value}'")
    else:
        parser_errors.append("Erro sintático no fim do ficheiro")


parser = yacc.yacc(write_tables=False, debug=False)

# Attach semantic state to parser object
parser.symbols = {}  # dict: var_name -> {type, line}
parser.semantic_errors = []


def parse_code(source, lexer=None):
    reset_parser_errors()
    parser.symbols = {}
    parser.semantic_errors = []
    ast = parser.parse(source, lexer=lexer)
    all_errors = list(parser_errors) + list(parser.semantic_errors)
    return ast, all_errors
