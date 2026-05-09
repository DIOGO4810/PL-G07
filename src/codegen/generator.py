class CodeGenerator:
    """
    Gerador de código máquina virtual.
    Percorre a AST gerada pelo parser/semantic analyzer e emite instruções da VM.
    """
    
    def __init__(self, output_file):
        """
        Inicializa o gerador de código.
        
        Args:
            output_file: Caminho para arquivo de saída (string)
        """
        self.output_file = output_file
        self.label_counter = 0
        self.current_unit = None
        self.unit_vars = {}    # {var_name: offset} para unit atual
        self.unit_var_types = {}
        self.array_info = {}   # {var_name: size} para arrays
        self.function_labels = {}  # {func_name: label} para CALL instructions
        self.function_local_counts = {}  # {func_name: num_locals} para POP cleanup
        self.is_in_function = False  # True se estamos a gerar código dentro de uma função
        self.func_args = []  # Lista de argumentos da função actual [arg_name1, arg_name2, ...]

    
    def append_instruction(self, instruction: str):
        """Escreve uma instrução para o ficheiro de saída."""
        with open(self.output_file, "a") as f:
            f.write(instruction + '\n')
    
    def new_label(self, prefix: str) -> str:
        """Gera um label único com letras A-Z e números."""
        self.label_counter += 1
        # Limpar prefix: apenas letras A-Z maiúsculas
        clean_prefix = ''.join(c.upper() for c in prefix if c.isalpha())
        # Usar contador simples com números
        return clean_prefix + str(self.label_counter)
    
    def generate(self, ast):
        """
        Percorre a AST completa e gera código.
        
        Estrutura:
        - Pré-pass: registar todas as funções
        - START (inicializar programa)
        - Processar PROGRAM unit (se existe)
        - STOP (após PROGRAM para evitar fall-through)
        - Processar FUNCTION/SUBROUTINE units (após STOP)
        """
        # Pré-pass: registar funções com labels e contar variáveis locais
        if ast and 'units' in ast:
            for unit in ast['units']:
                if unit.get('type') in ('function', 'function_unit'):
                    func_name = unit.get('name', 'UNKNOWN')
                    func_label = self.new_label(f"FUNC_{func_name}")
                    self.function_labels[func_name] = func_label
                    
                    # Count local variables (declarations that are not arguments)
                    func_args = unit.get('params', [])
                    local_count = 0
                    for stmt in unit.get('body', []):
                        if stmt.get('type') == 'declaration':
                            for var_decl in stmt.get('vars', []):
                                var_name = var_decl.get('name')
                                if var_name and var_name not in func_args:
                                    local_count += 1
                    
                    self.function_local_counts[func_name] = local_count
        
        self.append_instruction("START")
        
        if ast and 'units' in ast:
            # Phase 1: Process PROGRAM unit (if exists)
            has_program = False
            for unit in ast['units']:
                if unit.get('type') == 'program_unit':
                    has_program = True
                    self.generate_program(unit)
                    break  # Only one PROGRAM per file
            
            # Phase 2: Emit STOP after PROGRAM (prevents fall-through to functions)
            if has_program:
                self.append_instruction("STOP")
            
            # Phase 3: Process FUNCTION/SUBROUTINE units (after STOP so they're not executed automatically)
            for unit in ast['units']:
                if unit.get('type') in ('function', 'function_unit'):
                    self.generate_function(unit)
                elif unit.get('type') in ('subroutine', 'subroutine_unit'):
                    self.generate_subroutine(unit)
    

    def generate_program(self, program):
        """Gera código para um PROGRAM."""
        self.current_unit = program.get('name', '__program__')
        self.unit_vars = {}
        self.unit_var_types = {}  # Novo: mapear var_name → tipo
        self.array_info = {}  # Novo: rastrear arrays
        
        # Primeira passagem: coletar todas as variáveis declaradas
        self.collect_variables(program.get('body', []))
        
        # Alocar espaço para arrays na heap
        # Arrays são 0-indexed na VM
        for array_name, size in self.array_info.items():
            self.append_instruction(f"PUSHI {size}")
            self.append_instruction("ALLOCN")
            offset = self.get_var_offset(array_name)
            self.append_instruction(f"STOREG {self.get_var_offset(array_name)}")
        
        # Segunda passagem: gerar código com DO loop processing
        body = program.get('body', [])
        i = 0
        while i < len(body):
            stmt = body[i]
            
            # Se for um DO, precisa encontrar o CONTINUE correspondente
            if stmt.get('type') == 'do':
                target_label = stmt.get('target_label')
                # Encontrar o índice do CONTINUE com este label
                end_idx = i + 1
                while end_idx < len(body):
                    if (body[end_idx].get('type') == 'continue' and
                        body[end_idx].get('label') == target_label):
                        break
                    end_idx += 1
                
                # Gerar DO com body (statements entre DO e CONTINUE)
                do_body = body[i+1:end_idx]
                self.generate_do(stmt, do_body)
                i = end_idx + 1  # Pular para depois do CONTINUE
            else:
                self.generate_stmt(stmt)
                i += 1
    
    def generate_do(self, do_stmt, body=None):
        """
        Gera DO loop.
        
        Args:
            do_stmt: AST node do statement DO
            body: Lista de statements entre DO e CONTINUE (opcional)
                  Se None, usa stmt.get('body', [])
        """
        var = do_stmt.get('control_var')
        start_expr = do_stmt.get('start')
        end_expr = do_stmt.get('end')
        
        step_expr = do_stmt.get('step')
        if step_expr is None:
            step_expr = {'type': 'integer', 'value': 1}
        
        if body is None:
            body = do_stmt.get('body', [])
        
        label_loop = self.new_label("DOLOOP")
        label_end = self.new_label("DOEND")
        
        # Inicializar: var = start
        self.generate_expr(start_expr)
        self.write_var(var)
        
        # Loop
        self.append_instruction(f"{label_loop}:")
        
        # Condição: if var <= end, continua; else sai
        self.read_var(var)
        self.generate_expr(end_expr)
        self.append_instruction("INFEQ")
        self.append_instruction(f"JZ {label_end}")
        
        # Corpo do loop
        for s in body:
            self.generate_stmt(s)
        
        # Incrementar: var = var + step
        self.read_var(var)
        self.generate_expr(step_expr)
        self.append_instruction("ADD")
        self.write_var(var)
        
        self.append_instruction(f"JUMP {label_loop}")
        self.append_instruction(f"{label_end}:")
    
    def collect_variables(self, body):
        """Coleta todas as variáveis declaradas no corpo e seus tipos."""
        offset = 0
        for stmt in body:
            if stmt.get('type') == 'declaration':
                decl_type = stmt.get('decl_type', 'INTEGER_DECL')
                # Converter decl_type para tipo semântico
                type_map = {
                    'INTEGER_DECL': 'INTEGER',
                    'REAL_DECL': 'REAL',
                    'LOGICAL_DECL': 'LOGICAL',
                }
                var_type = type_map.get(decl_type, 'INTEGER')
                
                for var_decl in stmt.get('vars', []):
                    var_name = var_decl.get('name')
                    if var_name:
                        # Ignorar argumentos se estamos numa função
                        if self.is_in_function and var_name in self.func_args:
                            continue
                        
                        self.unit_vars[var_name] = offset
                        self.unit_var_types[var_name] = var_type
                        
                        # Rastrear arrays
                        array_size = var_decl.get('array_size')
                        if array_size:
                            size_val = array_size.get('value') if isinstance(array_size, dict) else array_size
                            self.array_info[var_name] = size_val
                        
                        offset += 1
    
    
    def generate_function(self, function):
        """Gera código para uma FUNCTION com a nova convenção de chamada.
        
        Stack layout:
        [retval_slot, arg1, arg2, ...]
        FP points to position after last argument
        
        Offsets (relative to FP):
        - Return slot: -(argc + 1)
        - Arguments: -argc, -(argc-1), ..., -1
        """
        func_name = function.get('name', 'UNKNOWN_FUNC')
        func_label = self.function_labels.get(func_name)
        
        # Marcar que estamos dentro de uma função
        self.is_in_function = True
        self.func_args = function.get('params', [])
        
        # Colectar variáveis da função
        self.current_unit = func_name
        self.unit_vars = {}
        self.unit_var_types = {}
        self.array_info = {}
        self.collect_variables(function.get('body', []))
        
        # Registar argumentos com offsets negativos: -(arg_count - position)
        arg_count = len(self.func_args)
        for position, arg_name in enumerate(self.func_args):
            self.unit_vars[arg_name] = -(arg_count - position)  # -arg_count, ..., -1
        
        # Label de entrada da função
        self.append_instruction(f"{func_label}:  // function {func_name} with {arg_count} arguments")
        
        # Allocate space for local variables
        local_count = self.function_local_counts.get(func_name, 0)
        if local_count > 0:
            self.append_instruction(f"PUSHN {local_count}  // allocate space for {local_count} local variables")
        
        # Generate function body (statements including RETURN)
        body = function.get('body', [])
        for stmt in body:
            self.generate_stmt(stmt)
        
        # Reset
        self.is_in_function = False
        self.func_args = []
    
    def generate_stmt(self, stmt):
        """Dispatcher para diferentes tipos de statements."""
        if not stmt:
            return
        
        # Ignorar statements marcados como dead (DCE)
        if stmt.get('dead'):
            return
        
        # Emitir label se este statement tem um
        if stmt.get('label'):
            label = f"LABEL{stmt['label']}"
            self.append_instruction(f"{label}:")
        
        stmt_type = stmt.get('type')
        
        if stmt_type == 'assignment':
            self.generate_assignment(stmt)
        elif stmt_type == 'print':
            self.generate_print(stmt)
        elif stmt_type == 'read':
            self.generate_read(stmt)
        elif stmt_type == 'if_block':
            self.generate_if_block(stmt)
        elif stmt_type == 'logical_if':
            self.generate_logical_if(stmt)
        elif stmt_type == 'do':
            self.generate_do(stmt)
        elif stmt_type == 'goto':
            self.generate_goto(stmt)
        elif stmt_type == 'continue':
            self.generate_continue(stmt)
        elif stmt_type == 'return':
            self.append_instruction("RETURN")
    
    def generate_assignment(self, stmt):
        """
        Gera código para atribuição: X = expr
        Com conversão de tipo automática.
        Stack order critical: STOREN precisa [address, index, value] com value no topo.
        """
        target = stmt.get('target')
        value = stmt.get('value')
        
        # Determinar tipos para conversão implícita
        target_type = self.unit_var_types.get(target['name'], 'INTEGER') if target['type'] == 'var_ref' else 'INTEGER'
        value_type = self.get_expr_type(value)
        
        # Armazenar em location
        if target['type'] == 'var_ref':
            # Variáveis simples: [value]
            self.generate_expr(value)
            self.insert_type_conversion(value_type, target_type)
            name = target['name']
            self.write_var(name)  # Usa STOREG, STOREL, ou STOREG especial para retorno
        
        elif target['type'] == 'array_ref':
            # Array indexing: NUMS(I) = value
            # Fortran usa 1-indexed, VM usa 0-indexed → converte I para I-1
            # Stack order: [address, index-1, value] com value no topo
            # STOREN tira [value, index, address] nesta ordem
            name = target['name']
            self.read_var(name)  # push address (fundo) - usa PUSHG ou PUSHL conforme contexto
            self.generate_expr(target['index'])  # index (meio): valor 1-indexed
            self.append_instruction("PUSHI 1")
            self.append_instruction("SUB  // converter de 1-indexed para 0-indexed")
            self.generate_expr(value)  # value (topo!) ✓
            self.insert_type_conversion(value_type, target_type)
            self.append_instruction("STOREN")  # Tira [value, index-1, address]
    
    def insert_type_conversion(self, from_type: str, to_type: str):
        """Insere instruções de conversão necessárias entre tipos."""
        if from_type == to_type:
            return  # Sem conversão necessária
        
        # Mapeamento de conversões
        if from_type == 'INTEGER' and to_type == 'REAL':
            self.append_instruction("ITOF")
        elif from_type == 'REAL' and to_type == 'INTEGER':
            self.append_instruction("FTOI")
        elif from_type == 'STRING' and to_type == 'INTEGER':
            self.append_instruction("ATOI")
        elif from_type == 'STRING' and to_type == 'REAL':
            self.append_instruction("ATOF")
        elif from_type == 'INTEGER' and to_type == 'STRING':
            self.append_instruction("STRI")
        elif from_type == 'REAL' and to_type == 'STRING':
            self.append_instruction("STRF")
    
    def generate_print(self, stmt):
        """
        Gera código para PRINT: PRINT *, expr1, expr2, ...
        
        Para cada item:
        - Gerar código da expressão
        - Emitir WRITEI/WRITEF/WRITES conforme tipo
        - Emitir WRITELN no final
        """
        for item in stmt.get('items', []):
            self.generate_expr(item)
            
            # Determinar tipo do item
            item_type = self.get_expr_type(item)
            
            if item_type == 'INTEGER':
                self.append_instruction("WRITEI")
            elif item_type == 'REAL':
                self.append_instruction("WRITEF")
            elif item_type == 'STRING':
                self.append_instruction("WRITES")
            elif item_type == 'LOGICAL':
                self.append_instruction("WRITEI")  # Lógicos como 0/1
        
        self.append_instruction("WRITELN")
    
    def generate_read(self, stmt):
        """
        Gera código para READ: READ *, X, Y, ...
        
        Para variáveis simples: READ → ATOI/ATOF → STOREG
        Para arrays: PUSHG addr → generate_expr(idx) → READ → ATOI/ATOF → STOREN
        
        Stack order crítica para arrays: [address, index, value] com value no topo
        """
        for target in stmt.get('targets', []):
            target_type = self.unit_var_types.get(target['name'], 'INTEGER')
            
            if target['type'] == 'var_ref':
                # Variável simples: READ → conversão → STOREG/STOREL
                self.append_instruction("READ")  # Lê string, empilha address
                if target_type == 'INTEGER':
                    self.append_instruction("ATOI")
                elif target_type == 'REAL':
                    self.append_instruction("ATOF")
                name = target['name']
                self.write_var(name)  # usa STOREG ou STOREL conforme contexto
            
            elif target['type'] == 'array_ref':
                # Array indexing: NUMS(I) ← value (do READ)
                # Fortran usa 1-indexed, VM usa 0-indexed → converte I para I-1
                # Stack order: [address, index-1, value] com value no topo
                # STOREN tira [value, index, address] nesta ordem
                name = target['name']
                self.read_var(name)  # push address (fundo) - usa PUSHG ou LOAD conforme contexto
                self.generate_expr(target['index'])  # index (meio)
                self.append_instruction("PUSHI 1")
                self.append_instruction("SUB  // converter de 1-indexed para 0-indexed")
                self.append_instruction("READ")  # value como string address (topo)
                if target_type == 'INTEGER':
                    self.append_instruction("ATOI")  # converte para integer
                elif target_type == 'REAL':
                    self.append_instruction("ATOF")  # converte para real
                # value agora está no topo ✓
                self.append_instruction("STOREN")  # Tira [value, index, address]
    
    def generate_if_block(self, stmt):
        """
        Gera código para IF...THEN...ELSE...END IF
        
        IF (cond) THEN
          block1
        ELSE
          block2
        END IF
        """
        label_else = self.new_label("IF_ELSE")
        label_end = self.new_label("IF_END")
        
        # Gerar código da condição
        self.generate_expr(stmt.get('condition'))
        self.append_instruction(f"JZ {label_else}")
        
        # Bloco THEN
        then_body = stmt.get('then_body')
        if then_body:
            for s in then_body:
                self.generate_stmt(s)
        self.append_instruction(f"JUMP {label_end}")
        
        # Bloco ELSE
        self.append_instruction(f"{label_else}:")
        else_body = stmt.get('else_body')
        if else_body:
            for s in else_body:
                self.generate_stmt(s)
        
        # Fim
        self.append_instruction(f"{label_end}:")
    
    def generate_logical_if(self, stmt):
        """
        Gera código para IF lógico: IF (cond) statement
        
        [gera cond]
        JZ LABEL_END
        [statement]
        LABEL_END:
        """
        label_end = self.new_label("LOGIF_END")
        
        self.generate_expr(stmt.get('condition'))
        self.append_instruction(f"JZ {label_end}")
        
        self.generate_stmt(stmt.get('statement'))
        
        self.append_instruction(f"{label_end}:")
    
    
    def generate_goto(self, stmt):
        """Gera JUMP para um label numérico Fortran."""
        label_ref = stmt.get('label_ref')
        self.append_instruction(f"JUMP LABEL{label_ref}")
    
    def generate_continue(self, stmt):
        """CONTINUE é frequentemente só um placeholder."""
        pass  # NOP or similar
    
    
    def generate_expr(self, expr):
        """
        Dispatcher para diferentes tipos de expressões.
        Deixa o resultado no topo da stack.
        """
        if not expr:
            return
        
        etype = expr.get('type')
        
        # Literais
        if etype == 'integer':
            self.append_instruction(f"PUSHI {expr['value']}")
        
        elif etype == 'real':
            self.append_instruction(f"PUSHF {expr['value']}")
        
        elif etype == 'string':
            # PUSHS escreve string em String Heap e empilha address
            self.append_instruction(f'PUSHS "{expr["value"]}"')
        
        elif etype == 'logical':
            value = 1 if expr.get('value') else 0
            self.append_instruction(f"PUSHI {value}")
        
        # Variáveis
        elif etype == 'var_ref':
            name = expr['name']
            self.read_var(name)  # usa PUSHG ou LOAD conforme contexto
        
        # Array indexing
        elif etype == 'array_ref':
            name = expr['name']
            self.generate_expr(expr['index'])
            self.read_var(name)  # push address base - usa PUSHG ou LOAD conforme contexto
            self.append_instruction("PADD")          # base + index
            self.append_instruction("LOAD 0")        # Load value at address
        
        # Operações binárias
        elif etype == 'binary_op':
            self.generate_binary_op(expr)
        
        # Operações unárias
        elif etype == 'unary_op':
            self.generate_unary_op(expr)
        
        # Array indexing ou chamadas de função
        elif etype == 'indexed_or_call':
            self.generate_indexed_or_call(expr)
    
    def generate_binary_op(self, expr):
        """Gera código para operação binária."""
        op = expr.get('op')
        left = expr.get('left')
        right = expr.get('right')
        
        # Gerar operandos
        self.generate_expr(left)
        self.generate_expr(right)
        
        # Mapeamento de operadores para instruções VM
        # Os operadores do parser usam nomes como 'TIMES', 'DIVIDE', etc
        op_map = {
            # Aritméticos
            'PLUS': 'ADD',
            '+': 'ADD',
            'MINUS': 'SUB',
            '-': 'SUB',
            'TIMES': 'MUL',
            '*': 'MUL',
            'DIVIDE': 'DIV',
            '/': 'DIV',
            'MOD': 'MOD',
            '%': 'MOD',
            # Comparação
            'LT': 'INF',
            '<': 'INF',
            'LE': 'INFEQ',
            '<=': 'INFEQ',
            'GT': 'SUP',
            '>': 'SUP',
            'GE': 'SUPEQ',
            '>=': 'SUPEQ',
            'EQ': 'EQUAL',
            '==': 'EQUAL',
            'NE': ('NOT', 'EQUAL'),  # Tuple: negar resultado de igualdade
            '!=': ('NOT', 'EQUAL'),
            # Lógicos
            'AND': 'AND',
            '.AND.': 'AND',
            'OR': 'OR',
            '.OR.': 'OR',
        }
        
        instr = op_map.get(op)
        if instr is None:
            # Operador desconhecido - log/ignorar
            return
        
        if isinstance(instr, tuple):
            # Ordem: primeira instrução depois segunda
            self.append_instruction(instr[0])
            self.append_instruction(instr[1])
        else:
            self.append_instruction(instr)
    
    def generate_unary_op(self, expr):
        """Gera código para operação unária."""
        op = expr.get('op')
        operand = expr.get('operand')
        
        self.generate_expr(operand)
        
        if op == '.NOT.':
            self.append_instruction("NOT")
        elif op == '-':
            self.append_instruction("PUSHI -1")
            self.append_instruction("MUL")
        elif op == '+':
            pass  # Sem fazer nada
    
    def generate_indexed_or_call(self, expr):
        """
        Gera código para array indexing ou chamada de função.
        Se é array: A(index) → PUSHG address; PUSHG index; LOADN 0
        Se é função: MOD(a, b) → PUSHI a; PUSHI b; MOD
        """
        name = expr.get('name')
        args = expr.get('args', [])
        
        # Verificar se é uma função Fortran intrínseca
        intrinsic_funcs = {
            'MOD': 'MOD',
            'ABS': 'ABS',
            'SQRT': 'SQRT',
            'SIN': 'SIN',
            'COS': 'COS',
            'ATAN': 'ATAN',
            'EXP': 'EXP',
            'LOG': 'LOG',
            'INT': 'INT',
            'FLOAT': 'FLOAT',
        }
        
        if name in intrinsic_funcs:
            # Função intrínseca: empilhar argumentos e chamar
            for arg in args:
                self.generate_expr(arg)
            instr = intrinsic_funcs[name]
            self.append_instruction(instr)
        else:
            # Pode ser: Array indexing ou User-defined function call
            if args:
                if name in self.array_info:
                    # Array indexing: NUMS(I)
                    # LOADN: tira index, address e carrega valor em address[index]
                    # Fortran usa 1-indexed, VM usa 0-indexed → converte I para I-1
                    # Stack: [address, index-1] → LOADN
                    offset = self.get_var_offset(name)
                    self.append_instruction(f"PUSHG {offset}")  # Endereço base do array
                    for arg in args:
                        self.generate_expr(arg)  # Índice (1-indexed)
                    self.append_instruction("PUSHI 1")
                    self.append_instruction("SUB  // converter de 1-indexed para 0-indexed")
                    self.append_instruction("LOADN")  # Carregar valor em address[index-1]
                else:
                    # User-defined function call: CONVRT(NUM, BASE)
                    # New convention:
                    # 1. PUSHI 0 - allocate return value slot
                    # 2. Push arguments left-to-right
                    # 3. PUSHA + CALL
                    # 4. After CALL, return value is in allocated slot
                    # 5. Need to pop arguments + return value
                    
                    argc = len(args)
                    
                    if name in self.function_labels:
                        func_label = self.function_labels[name]
                        
                        # 1. Allocate return value slot (will be modified by function)
                        self.append_instruction(f"PUSHI 0  // allocate return value slot")
                        
                        # 2. Push arguments left-to-right
                        for arg in args:
                            self.generate_expr(arg)
                        
                        # 3. Call function (CALL: FP = current SP, i.e., after last argument)
                        self.append_instruction(f"PUSHA {func_label}  // push function address")
                        self.append_instruction(f"CALL  // stack: [retval_slot, arg1, arg2, ...]; FP = after args")
                        
                        # 4. Remove arguments and local variables from stack
                        # Stack after CALL: [retval_slot, arg1, arg2, local1, local2, ...]
                        # RETURN already cleaned up locals (SP = FP), so they don't exist after RETURN
                        # But we need to account for them in the POP to restore SP correctly
                        local_count = self.function_local_counts.get(name, 0)
                        total_pop = argc + local_count
                        if total_pop > 0:
                            self.append_instruction(f"POP {total_pop}  // remove {argc} args + {local_count} locals, retval_slot stays on top")
                    else:
                        # Função não reconhecida
                        pass
            else:
                # Sem argumentos, é apenas uma variável
                self.read_var(name)  # usa PUSHG ou LOAD conforme contexto
    
    # ============ Utilitários ============
    
    def get_var_offset(self, var_name: str) -> int:
        """
        Retorna o offset de uma variável.
        Procura na tabela de variáveis da unit atual.
        """
        if var_name in self.unit_vars:
            return self.unit_vars[var_name]
        # Se não encontrar, cria um novo offset
        offset = len(self.unit_vars)
        self.unit_vars[var_name] = offset
        return offset
    
    def get_expr_type(self, expr) -> str:
        """Determina o tipo de uma expressão."""
        etype = expr.get('type')
        
        if etype == 'integer':
            return 'INTEGER'
        elif etype == 'real':
            return 'REAL'
        elif etype == 'string':
            return 'STRING'
        elif etype == 'logical':
            return 'LOGICAL'
        elif etype == 'var_ref':
            return self.unit_var_types.get(expr['name'], 'INTEGER')
        elif etype == 'array_ref':
            return self.unit_var_types.get(expr['name'], 'INTEGER')
        elif etype == 'binary_op':
            # Inferir tipo do operador
            op = expr.get('op')
            if op in ('<', '<=', '>', '>=', '==', '!=', '.AND.', '.OR.'):
                return 'LOGICAL'
            else:
                # Aritmética
                left_type = self.get_expr_type(expr['left'])
                return left_type  # Simplificado
        
        return "INTEGER"  # Default
    

    
    def read_var(self, var_name: str):
        """Emite PUSHG ou PUSHL conforme se está numa função ou não."""
        offset = self.get_var_offset(var_name)
        if self.is_in_function:
            self.append_instruction(f"PUSHL {offset}")  # Direct frame-relative access for arguments/locals
        else:
            self.append_instruction(f"PUSHG {offset}")
    
    def write_var(self, var_name: str):
        """Emite STOREG ou STOREL conforme se está numa função ou não.
        
        Special case: assigning to function name stores return value.
        With new convention, return value goes in slot at -(argc+1).
        """
        # Caso especial: assigning to function name
        if self.is_in_function and var_name == self.current_unit:
            # Store return value in allocated slot at -(argc+1)
            argc = len(self.func_args)
            offset = -(argc + 1)
            self.append_instruction(f"STOREL {offset}  // store return value in slot -(argc+1) = {offset}")
            return
        
        offset = self.get_var_offset(var_name)
        if self.is_in_function:
            self.append_instruction(f"STOREL {offset}")
        else:
            self.append_instruction(f"STOREG {offset}")
