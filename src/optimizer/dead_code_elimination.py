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
    elif expr_type == "indexed_or_call":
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


def find_matching_continue(stmts, do_index):
    """Find the CONTINUE statement that closes a DO at do_index."""
    target_label = stmts[do_index].get("target_label")
    for index in range(do_index + 1, len(stmts)):
        stmt = stmts[index]
        if (
            isinstance(stmt, dict)
            and stmt.get("type") == "continue"
            and stmt.get("label") == target_label
        ):
            return index
    return None


def iter_statements_in_order(stmts):
    """Yield statements in source order, descending into IF blocks."""
    for stmt in stmts or []:
        if not isinstance(stmt, dict):
            continue
        yield stmt
        if stmt.get("type") == "if_block":
            yield from iter_statements_in_order(stmt.get("then_body", []))
            yield from iter_statements_in_order(stmt.get("else_body", []))
        elif stmt.get("type") == "logical_if":
            then_stmt = stmt.get("then_stmt")
            if then_stmt is not None:
                yield from iter_statements_in_order([then_stmt])


def has_backward_goto(stmts):
    """Detect backward GOTO edges that form cycles."""
    ordered = list(iter_statements_in_order(stmts))
    label_positions = {}

    for index, stmt in enumerate(ordered):
        label = stmt.get("label")
        if label is not None:
            label_positions[label] = index

    for index, stmt in enumerate(ordered):
        if stmt.get("type") == "goto":
            target_index = label_positions.get(stmt.get("label_ref"))
            if target_index is not None and target_index < index:
                return True

    return False


def mark_dead_assignments(stmts, live_vars=None):
    """Mark dead assignments in a statement list.
    
    Args:
        stmts: List of statement nodes
        live_vars: Set of variables that are live after these statements
    
    Returns:
        Set of variables live before the first statement in stmts
    """
    if stmts is None or live_vars is None:
        live_vars = set() if live_vars is None else live_vars

    if stmts is None:
        return live_vars
    
    # Process statements backward
    index = len(stmts) - 1
    while index >= 0:
        stmt = stmts[index]
        if stmt is None or not isinstance(stmt, dict):
            index -= 1
            continue
        
        stmt_type = stmt.get("type")
        
        if stmt_type == "continue":
            index -= 1
            continue

        # Handle compound statements recursively
        if stmt_type == "if_block":
            then_body = stmt.get("then_body", [])
            else_body = stmt.get("else_body", [])
            then_live = mark_dead_assignments(then_body, live_vars.copy())
            else_live = mark_dead_assignments(else_body, live_vars.copy())
            
            # Variables in condition are read
            vars_read = extract_vars_from_expr(stmt.get("condition", {}))
            live_vars.update(then_live)
            live_vars.update(else_live)
            live_vars.update(vars_read)
        
        elif stmt_type == "do":
            end_index = find_matching_continue(stmts, index)
            if end_index is not None:
                body = stmts[index + 1:end_index]
                loop_live = live_vars.copy()
                while True:
                    body_live = mark_dead_assignments(body, loop_live.copy())
                    if body_live == loop_live:
                        break
                    loop_live = body_live
                live_vars.update(loop_live)
            
            # Variables in loop header are read
            live_vars.add(stmt.get("control_var"))
            live_vars.update(extract_vars_from_expr(stmt.get("start", {})))
            live_vars.update(extract_vars_from_expr(stmt.get("end", {})))
            live_vars.update(extract_vars_from_expr(stmt.get("step", {})))
        
        elif stmt_type == "logical_if":
            then_stmt = stmt.get("then_stmt")
            then_live = live_vars.copy()
            if then_stmt:
                then_live = mark_dead_assignments([then_stmt], live_vars.copy())
            
            vars_read = extract_vars_from_expr(stmt.get("condition", {}))
            live_vars.update(then_live)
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
                stmt.pop("dead", None)
                # Target is live: remove it (it's being overwritten)
                if target_var:
                    live_vars.discard(target_var)
                # Variables read in RHS become live
                live_vars.update(vars_read)
        
        else:
            # For other statement types, extract variables
            _, vars_read = extract_stmt_vars(stmt)
            live_vars.update(vars_read)

        index -= 1

    return live_vars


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
        if has_backward_goto(body):
            return unit
        live_vars = {unit["name"]} if unit_type == "function_unit" else set()
        mark_dead_assignments(body, live_vars)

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
