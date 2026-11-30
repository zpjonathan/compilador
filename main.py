"""Compilador del proyecto: Fases 1 a 4 (léxico, sintáctico, semántico, IR y MIPS)."""
# punto de entrada a consola,contiene las 4 fases del compilador,controla que salida se  imprime o 
#guarda segun la bandera pasada al ejecutarlo
import argparse
import os
import sys
from lexer import Lexer
from sintactico import Parser
from semantico import SemanticAnalyzer, format_table
from intermedio import IntermediateCodeGenerator, format_quads
from mips import MipsGenerator

#---------------------------------------------------------------------------------------
#CONFIGURACION DE CONSOLA
# -------------------------------------------------------------------------------------
def main() -> int: # lectura de archivo
    try: sys.stdout.reconfigure(encoding='utf-8')
    except AttributeError: pass
    cli=argparse.ArgumentParser(description='Compilador de lenguaje educativo a MIPS/MARS')
    cli.add_argument('archivo', help='Archivo fuente (.txt)')
    cli.add_argument('--tokens',action='store_true',help='Mostrar tokens')
    cli.add_argument('--ast',action='store_true',help='Mostrar árbol sintáctico')
    cli.add_argument('--cuadruplos','--ir',dest='ir',action='store_true',help='Generar y mostrar código intermedio')
    cli.add_argument('--asm','--mips',dest='asm',action='store_true',help='Generar archivo ensamblador MIPS (.asm)')
    cli.add_argument('-o','--salida',help='Ruta del archivo ASM de salida')
    args=cli.parse_args()
    try:
        with open(args.archivo,encoding='utf-8') as f: source=f.read()
    except OSError as e:
        print(f"No se pudo leer '{args.archivo}': {e}"); return 2
    #---------------------------------------------------------------------------
    #ANALISIS LEXICO ,SINTACTICO,CONTROL DE ANALISIS SEMANTICO
    #---------------------------------------------------------------------------
    tokens,lex_errors=Lexer(source).tokenize()
    if args.tokens:
        print('=== TOKENS ===')
        print(f"{'LÍNEA':<7}{'COL':<6}{'TIPO':<18}LEXEMA")
        for t in tokens: print(f"{t.line:<7}{t.column:<6}{t.type:<18}{t.value}")
        print()
    print(f'=== ERRORES LÉXICOS ({len(lex_errors)}) ===')
    for e in lex_errors: print(f'Línea {e.line}, columna {e.column}: {e.message}')
    if not lex_errors: print('Ninguno')
    print()
    ast,syn_errors=Parser(tokens).parse()
    print(f'=== ERRORES SINTÁCTICOS ({len(syn_errors)}) ===')
    for e in syn_errors: print(f'Línea {e.line}, columna {e.column}: {e.message}')
    if not syn_errors: print('Ninguno')
    print()
    if args.ast:
        print('=== ÁRBOL DE SINTAXIS ABSTRACTA ==='); print(ast.pretty()); print()
    sem_errors=[]; table=None
    if lex_errors or syn_errors:
        print('=== ANÁLISIS SEMÁNTICO OMITIDO ===\nCorrige los errores léxicos/sintácticos antes de continuar.')
    else:
        analyzer=SemanticAnalyzer(); table,sem_errors=analyzer.analyze(ast)
        print('=== TABLA DE SÍMBOLOS ==='); print(format_table(table)); print()
        print(f'=== ERRORES SEMÁNTICOS ({len(sem_errors)}) ===')
        for e in sem_errors: print(f'Línea {e.line}, columna {e.column}: {e.message}')
        if not sem_errors: print('Ninguno')
        print()
        
        #-------------------------------------------------------------------------------------------------
        # GENERACION DE CODIGO INTEMEDIO (IR),MIPS Y CODIGO DE SALIDA
        #-------------------------------------------------------------------------------------------
    errors=bool(lex_errors or syn_errors or sem_errors)
    if (args.ir or args.asm) and not errors:
        generator=IntermediateCodeGenerator()
        try: quads,types,return_types=generator.generate(ast)
        except ValueError as e:
            print(f"=== ERROR DE GENERACIÓN ===\n{e}")
            return 1
        if args.ir:
            print('=== CÓDIGO INTERMEDIO (CUÁDRUPLOS) ==='); print(format_quads(quads)); print()
        if args.asm:
            asm=MipsGenerator(quads,types,return_types).generate()
            output=args.salida or os.path.splitext(args.archivo)[0]+'.asm'
            try:
                with open(output,'w',encoding='utf-8') as f: f.write(asm)
            except OSError as e:
                print(f'No se pudo guardar el ASM: {e}'); return 2
            print(f'=== CÓDIGO MIPS GENERADO ===\nArchivo: {output}\n')
    elif (args.ir or args.asm) and errors:
        print('=== FASE 4 OMITIDA ===\nNo se genera código porque existen errores previos.')
    return 1 if errors else 0
if __name__=='__main__': sys.exit(main())
