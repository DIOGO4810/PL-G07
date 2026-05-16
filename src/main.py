import argparse
from pathlib import Path

from ast_pretty import format_ast
from lexer.lexer import lexer, lexer_errors, reset_lexer_errors
from parser.parser import parse_code
from semantic.analyzer import analyze_ast
from optimizer.dead_code_elimination import optimize_ast
from codegen.generator import CodeGenerator


def compile_source(source):
    reset_lexer_errors()
    lexer.lineno = 1
    ast, parse_errors = parse_code(source, lexer=lexer)
    errors = list(lexer_errors) + list(parse_errors)
    if ast is not None:
        errors.extend(analyze_ast(ast))
    return ast, errors


def main():
    parser = argparse.ArgumentParser(description="Compilador Fortran 77 (subset)")
    parser.add_argument("file", type=Path, help="Ficheiro fonte .f77")
    parser.add_argument("--print-ast", action="store_true", help="Mostra AST")
    parser.add_argument("--vm-output", type=Path, default=None, help="Ficheiro de saída do código VM")
    args = parser.parse_args()

    source = args.file.read_text(encoding="utf-8")
    ast, errors = compile_source(source)

    if errors:
        for err in errors:
            print(err)
        raise SystemExit(1)

    if args.print_ast:
        print(format_ast(ast))
    
    # Gerar código VM se solicitado
    if args.vm_output:
        ast = optimize_ast(ast)
        vm_output_path = args.vm_output
        vm_output_path.touch(exist_ok=True)
        with vm_output_path.open("r+") as f:
            f.truncate(0)
        generator = CodeGenerator(str(vm_output_path))
        generator.generate(ast)
        print(f"Código VM gerado em {args.vm_output}")
    
    print("Compilação sem erros.")


if __name__ == "__main__":
    main()
