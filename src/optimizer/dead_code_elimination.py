"""Dead Code Elimination (DCE) optimizer for AST.

Removes dead assignments where variables are written but never read afterward.
Supports simple statements, if blocks, and do loops.
"""


def extract_vars_from_expr(expr):
    """Extract all variable references from an expression."""
    if expr is None:
        return set()
    
    if not isinstance(expr, dict):
        return set()
    
    vars_used = set()
    expr_type = expr.get("type")
    
    if expr_type == "var_ref":
        vars_used.add(expr["name"])
    elif expr_type == "binary_op":
        vars_used.update(extract_vars_from_expr(expr.get("left")))
        vars_used.update(extract_vars_from_expr(expr.get("right")))
    elif expr_type == "unary_op":
        vars_used.update(extract_vars_from_expr(expr.get("operand")))
    elif expr_type == "function_call":
        for arg in expr.get("args", []):
            vars_used.update(extract_vars_from_expr(arg))
    elif expr_type == "array_ref":
        vars_used.add(expr["name"])
        vars_used.update(extract_vars_from_expr(expr.get("index")))
    elif expr_type == "literal":
        pass
    
    return vars_used


def extract_vars_from_location(location):
    """Extract variable written to and variables used in a location."""
    if not isinstance(location, dict):
        return None, set()
    
    loc_type = location.get("type")
    
    if loc_type == "var_ref":
        return location["name"], set()
    elif loc_type == "array_ref":
        var_written = location["name"]
        vars_used = extract_vars_from_expr(location.get("index", {}))
        return var_written, vars_used
    
    return None, set()


def extract_stmt_vars(stmt):
    """Extract (vars_written, vars_read) from a statement.
    
    Returns: (vars_written: set, vars_read: set)
    """
    if not isinstance(stmt, dict):
        return set(), set()
    
    stmt_type = stmt.get("type")
    vars_written = set()
    vars_read = set()
    
    if stmt_type == "assignment":
        target = stmt.get("target")
        value = stmt.get("value")
        
        var_target, vars_in_target = extract_vars_from_location(target)
        if var_target:
            vars_written.add(var_target)
        vars_read.update(vars_in_target)
        vars_read.update(extract_vars_from_expr(value))
    
    elif stmt_type == "print":
        for item in stmt.get("items", []):
            vars_read.update(extract_vars_from_expr(item))
    
    elif stmt_type == "read":
        for target in stmt.get("targets", []):
            var_target, vars_in_target = extract_vars_from_location(target)
            if var_target:
                vars_written.add(var_target)
            vars_read.update(vars_in_target)
    
    elif stmt_type == "if_block":
        vars_read.update(extract_vars_from_expr(stmt.get("condition")))
    
    elif stmt_type == "logical_if":
        vars_read.update(extract_vars_from_expr(stmt.get("condition")))
    
    elif stmt_type == "do":
        vars_read.add(stmt.get("control_var"))
        vars_read.update(extract_vars_from_expr(stmt.get("start")))
        vars_read.update(extract_vars_from_expr(stmt.get("end")))
        vars_read.update(extract_vars_from_expr(stmt.get("step")))
    
    elif stmt_type == "call_stmt":
        for arg in stmt.get("args", []):
            vars_read.update(extract_vars_from_expr(arg))
    
    return vars_written, vars_read


def mark_dead_assignments(stmts, live_vars=None):
    """Mark dead assignments in a statement list.
    
    Args:
        stmts: List of statement nodes
        live_vars: Set of variables that are live after these statements
    
    Returns:
        Modified stmts list with "dead" flag on dead assignments
    """
    if stmts is None or live_vars is None:
        live_vars = set() if live_vars is None else live_vars
    
    if stmts is None:
        return
    
    # Process statements backward
    for stmt in reversed(stmts):
        if stmt is None or not isinstance(stmt, dict):
            continue
        
        stmt_type = stmt.get("type")
        
        # Handle compound statements recursively
        if stmt_type == "if_block":
            then_body = stmt.get("then_body", [])
            else_body = stmt.get("else_body", [])
            mark_dead_assignments(then_body, live_vars.copy())
            mark_dead_assignments(else_body, live_vars.copy())
            
            # Variables in condition are read
            vars_read = extract_vars_from_expr(stmt.get("condition", {}))
            live_vars.update(vars_read)
        
        elif stmt_type == "do":
            body = stmt.get("body", [])
            mark_dead_assignments(body, live_vars.copy())
            
            # Variables in loop header are read
            live_vars.add(stmt.get("control_var"))
            live_vars.update(extract_vars_from_expr(stmt.get("start", {})))
            live_vars.update(extract_vars_from_expr(stmt.get("end", {})))
            live_vars.update(extract_vars_from_expr(stmt.get("step", {})))
        
        elif stmt_type == "logical_if":
            then_stmt = stmt.get("then_stmt")
            if then_stmt:
                mark_dead_assignments([then_stmt], live_vars.copy())
            
            vars_read = extract_vars_from_expr(stmt.get("condition", {}))
            live_vars.update(vars_read)
        
        # Mark dead assignments
        elif stmt_type == "assignment":
            _, vars_read = extract_stmt_vars(stmt)
            
            # Check if assigned variable is live (will be used later)
            target_var = None
            target = stmt.get("target", {})
            if isinstance(target, dict) and target.get("type") == "var_ref":
                target_var = target["name"]
            elif isinstance(target, dict) and target.get("type") == "array_ref":
                target_var = target["name"]
            
            # Mark as dead if target is not live
            if target_var and target_var not in live_vars:
                stmt["dead"] = True
                # Don't update live_vars for dead assignments
            else:
                # Target is live: remove it (it's being overwritten)
                if target_var:
                    live_vars.discard(target_var)
                # Variables read in RHS become live
                live_vars.update(vars_read)
        
        else:
            # For other statement types, extract variables
            _, vars_read = extract_stmt_vars(stmt)
            live_vars.update(vars_read)


def optimize_program_unit(unit):
    """Optimize a program or function unit by eliminating dead code.
    
    Args:
        unit: A program_unit or function_unit node
    
    Returns:
        The unit with dead assignments marked
    """
    if not isinstance(unit, dict):
        return unit
    
    unit_type = unit.get("type")
    if unit_type in ("program_unit", "function_unit", "subroutine_unit"):
        body = unit.get("body", [])
        mark_dead_assignments(body)
    
    return unit


def optimize_ast(ast):
    """Optimize entire AST by eliminating dead code.
    
    Args:
        ast: The program AST
    
    Returns:
        Modified AST with dead assignments marked
    """
    if not isinstance(ast, dict) or ast.get("type") != "program":
        return ast
    
    units = ast.get("units", [])
    for unit in units:
        optimize_program_unit(unit)
    
    return ast
