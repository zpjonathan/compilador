"""
MÓDULO: main.py
PROYECTO FINAL: COMPILADORES - FASE 2

Ejecuta el análisis léxico y después el sintáctico sobre un archivo fuente.

Uso:
    python main.py archivo.txt
    python main.py archivo.txt --tokens     (muestra también la lista de tokens)
"""

import sys

from lexer import Lexer
from sintactico import Parser


def main() -> int:
    args = sys.argv[1:]
    show_tokens = '--tokens' in args
    paths = [a for a in args if not a.startswith('--')]
    if len(paths) != 1:
        print("Uso: python main.py archivo.txt [--tokens]")
        return 2

    # Para que el árbol se imprima bien también en consolas con otra codificación
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

    try:
        with open(paths[0], encoding='utf-8') as f:
            code = f.read()
    except OSError as e:
        print(f"No se pudo leer '{paths[0]}': {e.strerror}")
        return 2

    # ---------- Fase 1: análisis léxico ----------
    tokens, lex_errors = Lexer(code).tokenize()

    if show_tokens:
        print("=== TOKENS ===")
        print(f"{'LÍNEA':<7}{'COL':<6}{'TIPO':<18}LEXEMA")
        for t in tokens:
            print(f"{t.line:<7}{t.column:<6}{t.type:<18}{t.value}")
        print()

    print(f"=== ERRORES LÉXICOS ({len(lex_errors)}) ===")
    for e in lex_errors:
        print(f"Línea {e.line}, columna {e.column}: {e.message}")
    if not lex_errors:
        print("Ninguno")
    print()

    # ---------- Fase 2: análisis sintáctico ----------
    ast, syn_errors = Parser(tokens).parse()

    print(f"=== ERRORES SINTÁCTICOS ({len(syn_errors)}) ===")
    for e in syn_errors:
        print(f"Línea {e.line}, columna {e.column}: {e.message}")
    if not syn_errors:
        print("Ninguno")
    print()

    title = "ÁRBOL DE SINTAXIS ABSTRACTA"
    if syn_errors:
        title += " (parcial: se omiten las sentencias con errores)"
    print(f"=== {title} ===")
    print(ast.pretty())

    return 1 if (lex_errors or syn_errors) else 0


if __name__ == "__main__":
    sys.exit(main())
