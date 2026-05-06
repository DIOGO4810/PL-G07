class SemanticError(Exception):
    def __init__(self, message, line=None):
        if line is not None:
            super().__init__(f"[linha {line}] {message}")
        else:
            super().__init__(message)
        self.message = message
        self.line = line


class SymbolTable:
    def __init__(self):
        self.scopes = [{}]

    def push(self):
        self.scopes.append({})

    def pop(self):
        self.scopes.pop()

    def declare(self, name, info, line):
        current = self.scopes[-1]
        if name in current:
            raise SemanticError(f"Redeclaração inválida de '{name}'", line)
        current[name] = info

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None


NUMERIC_TYPES = {"INTEGER", "REAL"}
BASIC_TYPES = {"INTEGER", "REAL", "LOGICAL"}

# Mapeamento de tokens de declaração para tipos internos
DECL_TO_TYPE = {
    "INTEGER_DECL": "INTEGER",
    "REAL_DECL": "REAL",
    "LOGICAL_DECL": "LOGICAL",
}


class SemanticAnalyzer:
    def __init__(self):
        self.errors = []
        self.functions = {}
        self.subroutines = {}
        self.labels_by_unit = {}

    def analyze(self, ast):
        self.errors = []
        self.functions = {
            "MOD": {
                "return_type": "INTEGER",
                "params": ["A", "B"],
                "line": 0,
            }
        }
        self.subroutines = {}
        self.labels_by_unit = {}

        if not ast:
            return self.errors

        self.collect_subprogram_headers(ast)
        for unit in ast.get("units", []):
            self.analyze_unit(unit)
        return self.errors

    def collect_subprogram_headers(self, ast):
        for unit in ast.get("units", []):
            utype = unit["type"]
            if utype == "function_unit":
                return_type = DECL_TO_TYPE.get(unit["return_type"], unit["return_type"])
                self.functions[unit["name"]] = {
                    "return_type": return_type,
                    "params": unit["params"],
                    "line": unit["line"],
                }
            elif utype == "subroutine_unit":
                self.subroutines[unit["name"]] = {
                    "params": unit["params"],
                    "line": unit["line"],
                }

    def analyze_unit(self, unit):
        symbols = SymbolTable()
        do_stack = []
        defined_labels = set()
        goto_refs = []

        return_type = DECL_TO_TYPE.get(unit["return_type"], unit["return_type"]) if unit["type"] == "function_unit" else None
        if unit["type"] == "function_unit":
            self.add_to_symbols(symbols, unit["name"], {"kind": "var", "data_type": return_type}, unit["line"])
            for param in unit["params"]:
                self.add_to_symbols(symbols, param, {"kind": "param", "data_type": "INTEGER"}, unit["line"])
        elif unit["type"] == "subroutine_unit":
            for param in unit["params"]:
                self.add_to_symbols(symbols, param, {"kind": "param", "data_type": "INTEGER"}, unit["line"])

        for statement in unit["body"]:
            label = statement.get("label")
            if label is not None:
                if label in defined_labels:
                    self.error("Label redeclarado", statement["line"])
                defined_labels.add(label)
            self.analyze_statement(statement, symbols, do_stack, goto_refs, defined_labels)

        for do_item in do_stack:
            self.error(
                f"DO com label {do_item['label']} sem CONTINUE correspondente",
                do_item["line"],
            )

        for line, target in goto_refs:
            if target not in defined_labels:
                self.error(f"GOTO para label inexistente: {target}", line)

    def analyze_statement(self, statement, symbols, do_stack, goto_refs, defined_labels):
        stype = statement["type"]
        line = statement["line"]

        if stype == "declaration":
            self.handle_declaration(statement, symbols)

        elif stype == "print":
            for item in statement["items"]:
                self.expr_type(item, symbols)

        elif stype == "read":
            for target in statement["targets"]:
                self.location_type(target, symbols, to_assign=True)

        elif stype == "assignment":
            self.handle_assignment(statement, symbols, line)

        elif stype in ("logical_if", "if_block"):
            self.handle_if(statement, stype, symbols, do_stack, goto_refs, defined_labels)

        elif stype == "do":
            self.handle_do(statement, symbols, do_stack, line)

        elif stype == "goto":
            goto_refs.append((line, statement["label_ref"]))

        elif stype == "continue":
            if statement.get("label") and do_stack and statement["label"] == do_stack[-1]["label"]:
                do_stack.pop()

        elif stype == "call_stmt":
            self.handle_call(statement, symbols, line)

        elif stype == "return":
            pass

    def handle_declaration(self, statement, symbols):
        decl_type = statement["decl_type"]
        decl_type = DECL_TO_TYPE.get(decl_type, decl_type)
        if decl_type not in BASIC_TYPES:
            self.error(f"Tipo não suportado: {decl_type}", statement["line"])
            return
        for decl in statement["vars"]:
            array_size = decl["array_size"]
            info = {"kind": "var", "data_type": decl_type, "is_array": array_size is not None}
            self.add_to_symbols(symbols, decl["name"], info, decl["line"])
            if array_size is not None:
                size_type = self.expr_type(array_size, symbols)
                if size_type != "INTEGER":
                    self.error("Dimensão de array deve ser INTEGER", decl["line"])

    def handle_assignment(self, statement, symbols, line):
        target = statement["target"]
        value = statement["value"]
        
        # Validar que o target foi declarado
        target_type = self.location_type(target, symbols, to_assign=True)
        if target_type is None:
            return
        
        # Validar tipo da expressão
        value_type = self.expr_type(value, symbols)
        if value_type is None:
            return
        
        # Verificar compatibilidade
        if not self.is_assignable(target_type, value_type):
            self.error(
                f"Tipo incompatível em atribuição: {target_type} ← {value_type}",
                line
            )

    def handle_if(self, statement, stype, symbols, do_stack, goto_refs, defined_labels):
        cond_type = self.expr_type(statement["condition"], symbols)
        if cond_type != "LOGICAL":
            self.error("Condição de IF deve ser LOGICAL", statement["line"])

        if stype == "logical_if":
            self.analyze_statement(statement["then_stmt"], symbols, do_stack, goto_refs, defined_labels)
        else:  # if_block
            for inner in statement["then_body"]:
                self.analyze_statement(inner, symbols, do_stack, goto_refs, defined_labels)
            for inner in statement["else_body"] or []:
                self.analyze_statement(inner, symbols, do_stack, goto_refs, defined_labels)

    def handle_do(self, statement, symbols, do_stack, line):
        target = statement["target_label"]
        control_var = statement["control_var"]
        var = symbols.lookup(control_var)
        if var is None:
            self.error(f"Variável de controlo DO não declarada: {control_var}", line)
        elif var.get("data_type") != "INTEGER":
            self.error("Variável de controlo DO deve ser INTEGER", line)

        start_type = self.expr_type(statement["start"], symbols)
        end_type = self.expr_type(statement["end"], symbols)
        step = statement["step"]
        step_type = self.expr_type(step, symbols) if step is not None else "INTEGER"
        for t in (start_type, end_type, step_type):
            if t != "INTEGER":
                self.error("Expressões de DO devem ser INTEGER", line)
        do_stack.append({"label": target, "line": line})

    def handle_call(self, statement, symbols, line):
        sub = self.subroutines.get(statement["name"])
        if sub is None:
            self.error(f"SUBROUTINE não declarada: {statement['name']}", line)
            return
        if len(statement["args"]) != len(sub["params"]):
            self.error(
                f"Número de argumentos inválido em CALL {statement['name']}: "
                f"{len(statement['args'])} != {len(sub['params'])}",
                line,
            )
        for arg in statement["args"]:
            self.expr_type(arg, symbols)

    def location_type(self, location, symbols, to_assign=False):
        ltype = location["type"]
        if ltype == "var_ref":
            sym = symbols.lookup(location["name"])
            if sym is None:
                self.error(f"Variável não declarada: {location['name']}", location["line"])
                return "INTEGER"
            if sym.get("is_array") and to_assign:
                return sym["data_type"]
            return sym["data_type"]
        if ltype == "array_ref":
            sym = symbols.lookup(location["name"])
            if sym is None:
                self.error(f"Array não declarado: {location['name']}", location["line"])
                return "INTEGER"
            if not sym.get("is_array"):
                self.error(f"'{location['name']}' não é array", location["line"])
            idx_type = self.expr_type(location["index"], symbols)
            if idx_type != "INTEGER":
                self.error("Índice de array deve ser INTEGER", location["line"])
            return sym.get("data_type", "INTEGER")
        self.error("Location inválida", location.get("line"))
        return "INTEGER"

    def expr_type(self, expr, symbols):
        etype = expr["type"]
        line = expr["line"]

        # Literal types
        if etype == "integer":
            return "INTEGER"
        if etype == "real":
            return "REAL"
        if etype == "logical":
            return "LOGICAL"
        if etype == "string":
            return "STRING"

        # Variable/array reference
        if etype in {"var_ref", "array_ref"}:
            return self.location_type(expr, symbols)

        # Unary operation
        if etype == "unary_op":
            return self.handle_unary_op(expr, symbols, line)

        # Binary operation
        if etype == "binary_op":
            return self.binary_type(expr, symbols)

        # Function call or array indexing
        if etype == "indexed_or_call":
            return self.handle_indexed_or_call(expr, symbols, line)

        self.error("Expressão inválida", line)
        return "INTEGER"

    def handle_unary_op(self, expr, symbols, line):
        op = expr["op"]
        operand_type = self.expr_type(expr["operand"], symbols)
        if op == "NOT":
            if operand_type != "LOGICAL":
                self.error("Operador NOT exige LOGICAL", line)
            return "LOGICAL"
        if op == "UMINUS":
            if operand_type not in NUMERIC_TYPES:
                self.error("Menos unário exige tipo numérico", line)
            return operand_type

    def handle_indexed_or_call(self, expr, symbols, line):
        name = expr["name"]
        args = expr["args"]
        sym = symbols.lookup(name)

        # It's an array reference
        if sym and sym.get("is_array"):
            if len(args) != 1:
                self.error(
                    f"Array '{name}' requer exatamente 1 índice",
                    line,
                )
            else:
                idx_type = self.expr_type(args[0], symbols)
                if idx_type != "INTEGER":
                    self.error("Índice de array deve ser INTEGER", line)
            return sym["data_type"]

        # It's a function call
        fn = self.functions.get(name)
        if fn is None:
            self.error(f"FUNCTION não declarada: {name}", line)
            return "INTEGER"
        if len(args) != len(fn["params"]):
            self.error(
                f"Número de argumentos inválido em FUNCTION {name}: "
                f"{len(args)} != {len(fn['params'])}",
                line,
            )
        for arg in args:
            self.expr_type(arg, symbols)
        return fn["return_type"]

    def binary_type(self, expr, symbols):
        op = expr["op"]
        line = expr["line"]
        left = self.expr_type(expr["left"], symbols)
        right = self.expr_type(expr["right"], symbols)

        if op in {"PLUS", "MINUS", "TIMES", "DIVIDE", "POWER"}:
            if left not in NUMERIC_TYPES or right not in NUMERIC_TYPES:
                self.error("Operação aritmética exige tipos numéricos", line)
                return "INTEGER"
            if "REAL" in {left, right}:
                return "REAL"
            return "INTEGER"

        if op in {"LT", "LE", "GT", "GE", "EQ", "NE"}:
            if left == "STRING" or right == "STRING":
                self.error("Comparação com STRING não suportada", line)
            return "LOGICAL"

        if op in {"AND", "OR"}:
            if left != "LOGICAL" or right != "LOGICAL":
                self.error(f"Operador {op} exige operandos LOGICAL", line)
            return "LOGICAL"

        self.error(f"Operador inválido: {op}", line)
        return "INTEGER"

    def add_to_symbols(self, symbols, name, info, line):
        current = symbols.scopes[-1]
        existing = current.get(name)
        if existing is not None and existing.get("kind") == "param" and info.get("kind") == "var":
            existing["data_type"] = info.get("data_type", existing.get("data_type"))
            existing["is_array"] = info.get("is_array", False)
            return
        try:
            symbols.declare(name, info, line)
        except SemanticError as err:
            self.error(str(err), line)

    def is_assignable(self, dest, src):
        if dest == src:
            return True
        # Conversões numéricas implícitas permitidas
        if (dest == "REAL" and src == "INTEGER") or (dest == "INTEGER" and src == "REAL"):
            return True
        return False

    def error(self, message, line=None):
        if line is not None:
            self.errors.append(f"[linha {line}] {message}")
        else:
            self.errors.append(message)


def analyze_ast(ast):
    analyzer = SemanticAnalyzer()
    return analyzer.analyze(ast)
