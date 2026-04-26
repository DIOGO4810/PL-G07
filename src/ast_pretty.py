def _ordered_dict_items(value):
    ordered_keys = []
    if "type" in value:
        ordered_keys.append("type")
    if "line" in value:
        ordered_keys.append("line")
    ordered_keys.extend(key for key in value.keys() if key not in {"type", "line"})
    return [(key, value[key]) for key in ordered_keys]


def _dict_title(value):
    node_type = value.get("type")
    line = value.get("line")
    if node_type is not None and line is not None:
        return f"{node_type} (line {line})"
    if node_type is not None:
        return str(node_type)
    if line is not None:
        return f"node (line {line})"
    return "node"


def _append_tree_lines(label, value, lines, prefix, is_last):
    branch = "`-- " if is_last else "|-- "
    next_prefix = prefix + ("    " if is_last else "|   ")

    if isinstance(value, dict):
        lines.append(f"{prefix}{branch}{label}: {_dict_title(value)}")
        items = [(k, v) for k, v in _ordered_dict_items(value) if k not in {"type", "line"}]
        for index, (child_label, child_value) in enumerate(items):
            _append_tree_lines(
                child_label,
                child_value,
                lines,
                next_prefix,
                index == len(items) - 1,
            )
        return

    if isinstance(value, list):
        lines.append(f"{prefix}{branch}{label}: list[{len(value)}]")
        for index, item in enumerate(value):
            _append_tree_lines(
                f"[{index}]",
                item,
                lines,
                next_prefix,
                index == len(value) - 1,
            )
        return

    lines.append(f"{prefix}{branch}{label}: {repr(value)}")


def format_ast(value):
    if isinstance(value, dict):
        lines = [_dict_title(value)]
        items = [(k, v) for k, v in _ordered_dict_items(value) if k not in {"type", "line"}]
        for index, (label, item) in enumerate(items):
            _append_tree_lines(label, item, lines, "", index == len(items) - 1)
        return "\n".join(lines)

    if isinstance(value, list):
        lines = [f"list[{len(value)}]"]
        for index, item in enumerate(value):
            _append_tree_lines(f"[{index}]", item, lines, "", index == len(value) - 1)
        return "\n".join(lines)

    return repr(value)

