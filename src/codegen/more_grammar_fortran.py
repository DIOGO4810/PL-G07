"""
Features para futuro suporte de gramática Fortran expandida.

Este arquivo contém implementações de features que não estão atualmente
em uso mas podem ser precisas no futuro:

1. SUBROUTINE generation
2. CALL statements (subroutines)
3. Multi-dimensional arrays
4. Allocatable arrays
"""

# ============ SUBROUTINE GENERATION ============

def generate_subroutine(self, subroutine):
    """
    Gera código para uma SUBROUTINE.
    
    SUBROUTINEs são semelhantes a FUNCTIONs mas:
    - Não retornam valor
    - Não precisam de PUSHI 0 na chamada
    - Stack cleanup é apenas POP argc (sem locals)
    
    SUBROUTINE FOO(X, Y)
        INTEGER X, Y
        PRINT *, X
        RETURN
    END SUBROUTINE
    
    Generated:
        LABELFOO1:
        PUSHL -2  (arg X)
        PUSHL -1  (arg Y)
        ... body ...
        RETURN
    """
    # Implementação similar a FUNCTION mas sem return value slot
    sub_name = subroutine.get('name', 'UNKNOWN_SUB')
    sub_label = self.function_labels.get(sub_name)
    
    # Set context
    self.is_in_function = True
    self.func_args = subroutine.get('params', [])
    
    # Collect variables
    self.current_unit = sub_name
    self.unit_vars = {}
    self.unit_var_types = {}
    self.array_info = {}
    self._collect_variables(subroutine.get('body', []))
    
    # Register arguments
    arg_count = len(self.func_args)
    for position, arg_name in enumerate(self.func_args):
        self.unit_vars[arg_name] = -(arg_count - position)  # -arg_count, ..., -1
    
    # Emit subroutine label
    self.append_instruction(f"{sub_label}:  // subroutine {sub_name} with {arg_count} arguments")
    
    # Generate body
    for stmt in subroutine.get('body', []):
        self.generate_stmt(stmt)
    
    # Reset context
    self.is_in_function = False
    self.func_args = []


# ============ SUBROUTINE CALL ============

def generate_call(self, stmt):
    """
    Gera código para CALL subroutine(args)
    
    Implementação para suporte a SUBROUTINE (diferente de FUNCTION).
    
    Stack layout:
    [arg1, arg2, ..., retaddr]
    
    Vs FUNCTION:
    [retval_slot, arg1, arg2, ..., retaddr]
    
    CALL statements:
    [push argumentos]
    PUSHA LABEL_subroutine
    CALL
    (no cleanup needed - RETURN in subroutine handles cleanup)
    
    Example:
        CALL MYSUB(X, Y)
        generates:
        PUSHG 0      (X)
        PUSHG 1      (Y)
        PUSHA LABELMYSUB1
        CALL
    """
    name = stmt.get('name')
    args = stmt.get('args', [])
    
    # Push argumentos (left-to-right)
    for arg in args:
        self.generate_expr(arg)
    
    # Call subroutine
    if name in self.function_labels:
        label = self.function_labels[name]
        self.append_instruction(f"PUSHA {label}  // push subroutine address")
        self.append_instruction("CALL")
        # No POP needed here - RETURN in subroutine handles cleanup
    else:
        # Subroutine não encontrada
        pass


# ============ MULTI-DIMENSIONAL ARRAY SUPPORT ============

def generate_multidim_array_indexing():
    """
    Para futuro suporte a arrays multi-dimensionais.
    
    Fortran: A(i, j, k) em array A(N, M, L)
    
    Offset calculation:
    A[i][j][k] = base + i*M*L + j*L + k
    
    Currently only 1D arrays are supported:
    A[i] = base + i
    
    To implement 2D:
    1. Track array dimensions in _collect_variables()
    2. Parse multi-index expressions in generate_expr()
    3. Calculate linear offset via formula above
    """
    pass


# ============ ALLOCATABLE ARRAYS ============

def handle_allocatable_arrays():
    """
    Para suporte a ALLOCATABLE e ALLOCATE.
    
    FORTRAN:
    INTEGER, ALLOCATABLE :: A(:)
    ALLOCATE(A(N))
    DEALLOCATE(A)
    
    Currently arrays are static-sized at declaration.
    Dynamic allocation would need:
    - Tracking which arrays are ALLOCATABLE
    - Emit ALLOCN at runtime (in code generation)
    - Track allocation status
    """
    pass

