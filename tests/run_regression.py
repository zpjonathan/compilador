"""Pruebas de regresión del compilador. Ejecutar: python tests/run_regression.py"""
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable


def run(source: str, *options: str, output: Path | None = None):
    command = [PYTHON, str(ROOT / "main.py"), str(ROOT / source), *options]

    if output is not None:
        command.extend(["-o", str(output)])

    return subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

def check(name: str, condition: bool, details: str = ""):
    if condition:
        print(f"[OK] {name}")
    else:
        print(f"[FAIL] {name}" + (f": {details}" if details else ""))
        raise SystemExit(1)


def main():
    # El código fuente del proyecto debe compilar sin errores de Python.
    py_files = [ROOT / name for name in ("lexer.py", "sintactico.py", "semantico.py", "intermedio.py", "mips.py", "main.py")]
    compile_result = subprocess.run([PYTHON, "-m", "py_compile", *map(str, py_files)], cwd=ROOT, capture_output=True, text=True)
    check("Sintaxis de todos los módulos Python", compile_result.returncode == 0, compile_result.stderr)

    r = run("tests/caso_valido.txt")
    check("Caso léxico/sintáctico/semántico válido", r.returncode == 0, r.stdout + r.stderr)

    r = run("tests/caso_error.txt")
    check("Caso con errores léxicos y sintácticos", r.returncode != 0 and "ERRORES LÉXICOS (3)" in r.stdout and "ERRORES SINTÁCTICOS (3)" in r.stdout)

    r = run("tests/semantico_error.txt")
    check("Detecta los 16 errores semánticos del caso de referencia", "ERRORES SEMÁNTICOS (16)" in r.stdout)

    r = run("tests/semantico_valido.txt", "--cuadruplos")
    check("Caso semánticamente válido sin main", "ERRORES SEMÁNTICOS (0)" in r.stdout and "declarar una función 'main'" in r.stdout)

    r = run("tests/fase4_demo.txt", "--cuadruplos")
    check("Generación de cuádruplos de la demostración", r.returncode == 0 and "(if_false" in r.stdout and "(call, imprimir" in r.stdout)

    with tempfile.TemporaryDirectory() as temp:
        asm = Path(temp) / "demo.asm"
        r = run("tests/fase4_demo.txt", "--cuadruplos", "--asm", output=asm)
        check("Generación MIPS de la demostración", r.returncode == 0 and asm.exists(), r.stdout + r.stderr)
        check("ASM contiene entry, función main y salida", all(part in asm.read_text(encoding="utf-8") for part in (".text", "f_main:", "__program_call:", "li $v0, 10")))

        asm = Path(temp) / "defaults.asm"
        r = run("tests/regression/defaults.txt", "--cuadruplos", "--asm", output=asm)
        check("Inicialización por defecto de int y float", r.returncode == 0 and "(=, 0, , x)" in r.stdout and "(=, 0.0, , y)" in r.stdout)
        check("Impresión de float en ASM", "li $v0, 3" in asm.read_text(encoding="utf-8"))

        asm = Path(temp) / "promotions.asm"
        r = run("tests/regression/promotions.txt", "--cuadruplos", "--asm", output=asm)
        check("Promoción int->float en argumento y retorno", r.returncode == 0 and r.stdout.count("(itof,") >= 2, r.stdout)
        check("Condición float compara contra 0.0", "c.eq.d $f0, $f2" in asm.read_text(encoding="utf-8"))

        asm = Path(temp) / "strings.asm"
        r = run("tests/regression/string_ops.txt", "--cuadruplos", "--asm", output=asm)
        text = asm.read_text(encoding="utf-8") if asm.exists() else ""
        check("Concatenación y comparación de strings", r.returncode == 0 and "jal __concat" in text and "jal __strequal" in text)
        check("String se imprime como cadena", "li $v0, 4" in text)

        asm = Path(temp) / "for.asm"
        r = run("tests/regression/for_loop.txt", "--cuadruplos", "--asm", output=asm)
        check("for con declaración, condición, paso y ámbito", r.returncode == 0 and "(goto" in r.stdout and "Ámbito" in r.stdout and "for" in r.stdout)

        asm = Path(temp) / "for_optional.asm"
        r = run("tests/regression/for_optional.txt", "--cuadruplos", "--asm", output=asm)
        check("for con partes opcionales", r.returncode == 0, r.stdout + r.stderr)

        asm = Path(temp) / "param_t1.asm"
        r = run("tests/regression/parameter_t1.txt", "--cuadruplos", "--asm", output=asm)
        check("Parámetro llamado t1 se renombra sin perder su tipo", r.returncode == 0 and "itof" in r.stdout and "v_t1_" in r.stdout, r.stdout)

        asm = Path(temp) / "global_collision.asm"
        r = run("tests/regression/global_name_collision.txt", "--cuadruplos", "--asm", output=asm)
        check("No colisionan nombres fuente con variables internas", r.returncode == 0 and "v_t1_2" in r.stdout, r.stdout)

        asm = Path(temp) / "global_call.asm"
        r = run("tests/regression/global_call.txt", "--cuadruplos", "--asm", output=asm)
        text = asm.read_text(encoding="utf-8") if asm.exists() else ""
        check("Inicializador global puede llamar a una función antes de main", r.returncode == 0 and "__entry:" in text and "jal f_duplicar" in text and "__program_call:" in text)
        check("Se libera el marco de temporales globales", "libera temporales de inicialización global" in text)

    r = run("tests/regression/missing_return.txt")
    check("Detecta función no-void sin retorno en todas las rutas", "no garantiza retornar" in r.stdout)

    print("\nTodas las pruebas de regresión pasaron.")


if __name__ == "__main__":
    main()
