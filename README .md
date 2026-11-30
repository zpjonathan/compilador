# Compilador — Fases 1 a 4

Proyecto  de un compilador implementado en Python. El compilador procesa un programa fuente mediante cuatro fases: análisis léxico, análisis sintáctico, análisis semántico y generación de código intermedio y ensamblador MIPS.

INTEGRANTES: kelyn Marcella Cruz Alvarado
             Ovidio Jhonatan Zacapa Patriz

---

## 1. Requisitos

- Python 3.10 o superior.
- MARS 4.5 para ensamblar y ejecutar el código MIPS generado.
- No se requieren paquetes externos de Python.



## 2. Estructura del proyecto

| Archivo / carpeta | Descripción |
|---|---|
| `lexer.py` | Fase 1: tokenización y detección de errores léxicos. |
| `sintactico.py` | Fase 2: parser, comprobación de la estructura gramatical y construcción del AST. |
| `semantico.py` | Fase 3: tabla de símbolos, ámbitos, tipos, declaraciones, llamadas y retornos. |
| `intermedio.py` | Fase 4A: generación de código intermedio en forma de cuádruplos. |
| `mips.py` | Fase 4B: traducción del código intermedio a ensamblador MIPS. |
| `main.py` | Punto de entrada: coordina las fases y permite mostrar tokens, AST, cuádruplos y generar ASM. |
| `GRAMATICA.md` | Gramática del lenguaje implementado. |
| `tests/` | Programas de prueba y pruebas de regresión. |

---

## 3. Cómo compilar un programa

Abre PowerShell o una terminal de VS Code en la carpeta raíz del proyecto (la carpeta que contiene `main.py`).

### 3.1 Ejecutar el análisis del programa

```powershell
python main.py tests/caso_valido.txt
```

El comando ejecuta el análisis léxico, sintáctico y semántico. Si no existen errores, el programa puede continuar con la generación de código según las opciones utilizadas.

### 3.2 Mostrar los tokens y el AST

```powershell
python main.py tests/caso_valido.txt --tokens --ast
```

- `--tokens`: muestra los tokens reconocidos por el lexer.
- `--ast`: muestra el árbol de sintaxis abstracta (AST).

### 3.3 Mostrar el código intermedio

```powershell
python main.py tests/fase4_demo.txt --cuadruplos
```

### 3.4 Generar ensamblador MIPS

```powershell
python main.py tests/fase4_demo.txt --asm
```

El código ensamblador se genera en un archivo `.asm`. Si se desea especificar el nombre o ubicación del archivo de salida:

```powershell
python main.py tests/fase4_demo.txt --asm -o programa.asm
```

### 3.5 Generar cuádruplos y ensamblador en una misma ejecución

```powershell
python main.py tests/fase4_demo.txt --cuadruplos --asm
```

También se aceptan `--ir` como alias de `--cuadruplos` y `--mips` como alias de `--asm`.

---

## 4. Ensamblar y ejecutar en MARS

1. Genera el archivo `.asm` utilizando la opción `--asm`.
2. Abre **MARS 4.5**.
3. Selecciona **File → Open** y abre el archivo `.asm` generado.
4. Selecciona **Run → Assemble** (o el botón Assemble).
5. Si el ensamblado no muestra errores, selecciona **Run → Go**.
6. Revisa la salida del programa en la ventana **Run I/O**.

### Ejemplo

Desde la terminal:

```powershell
python main.py tests/fase4_demo.txt --asm -o tests/fase4_demo.asm
```

Después abre `tests/fase4_demo.asm` en MARS y utiliza **Assemble** y **Go**.



---

## 5. Código intermedio: cuádruplos

El código intermedio representa las operaciones del programa en una forma sencilla que facilita su traducción a ensamblador. En este proyecto se utiliza una representación de cuádruplos.

Un cuádruplo se puede interpretar mediante cuatro campos:

| Campo | Significado |
|---|---|
| `operador` | Operación que se ejecuta (`+`, `-`, `*`, `/`, asignación, salto, llamada, etc.). |
| `argumento1` | Primer operando, cuando la operación lo necesita. |
| `argumento2` | Segundo operando, cuando la operación lo necesita. |
| `resultado` | Variable o temporal donde se guarda el resultado, o destino de un salto. |

Los nombres de temporales, etiquetas y la disposición de los campos pueden variar según la salida concreta del generador.

### Operaciones comunes

| Operación | Propósito |
|---|---|
| `+`, `-`, `*`, `/` | Operaciones aritméticas. |
| Comparaciones | Evalúan relaciones entre valores. |
| `=` | Copia/asignación de un valor. |
| `label` | Marca una posición del código. |
| `goto` | Salto incondicional. |
| `if_false` | Salto cuando una condición resulta falsa. |
| `param` | Preparación de un argumento para una llamada. |
| `call` | Invocación de una función. |
| `return` | Retorno de una función. |
| `print` | Salida de un valor o texto. |

### Ejemplo comentado

Código fuente ilustrativo:

```c
int main() {
    int a = 4;
    int b = 3;
    int resultado = a + b;
    imprimir(resultado);
    return 0;
}
```

Representación conceptual de los cuádruplos:

```text
(=, 4, -, a)              # Guarda 4 en a
(=, 3, -, b)              # Guarda 3 en b
(+, a, b, t1)             # Suma a y b; guarda el resultado temporal t1
(=, t1, -, resultado)     # Copia el temporal a resultado
(print, resultado, -, -)  # Imprime resultado
(return, 0, -, -)         # Retorna 0 desde main
```

Este ejemplo explica la idea de la representación intermedia. La salida exacta puede incluir etiquetas, temporales u operaciones adicionales dependiendo de cómo el generador traduzca cada nodo del AST.

---

## 6. Registro de activación (stack frame)

El compilador utiliza la pila para manejar llamadas a funciones, parámetros, direcciones de retorno, registros guardados, variables locales y temporales.

Esquema conceptual del registro de activación:

```text
              Direcciones mayores
              ┌───────────────────────────┐
              │ Argumentos de la función  │
              │ (por ejemplo, 16($fp),    │
              │  24($fp), 32($fp), ...)   │
              ├───────────────────────────┤
              │ Dirección de retorno ($ra)│
              ├───────────────────────────┤
              │ $fp anterior              │
        $fp → ├───────────────────────────┤
              │ Área de contexto/reserva  │
              │ (espacio de la función)   │
              ├───────────────────────────┤
              │ Variables locales         │
              │ Temporales                │
              │ (offsets negativos de $fp)│
              └───────────────────────────┘
              Direcciones menores
```

### Descripción

- **Argumentos:** se acceden mediante desplazamientos positivos respecto de `$fp`, según la convención implementada.
- **`$ra`:** guarda la dirección a la que debe regresar la función cuando termina.
- **`$fp` anterior:** permite restaurar el marco de la función que llamó.
- **Área de contexto:** espacio reservado por el prólogo de la función.
- **Variables locales y temporales:** se ubican en el marco actual y se acceden usando desplazamientos negativos respecto de `$fp`.
- **Prólogo y epílogo:** cada función prepara su marco al entrar y restaura el estado de la pila antes de retornar.

Los desplazamientos concretos dependen de la función y de la cantidad de parámetros, variables y temporales que se generen.

---

## 7. Resumen de las fases del compilador

### Fase 1 — Análisis léxico (`lexer.py`)

Lee el texto fuente carácter por carácter y lo agrupa en tokens (identificadores, palabras reservadas, operadores, números, símbolos, cadenas, etc.). También informa errores léxicos, incluyendo la ubicación cuando está disponible.

**Entrada:** código fuente.  
**Salida:** secuencia de tokens y errores léxicos.

### Fase 2 — Análisis sintáctico (`sintactico.py`)

Recibe los tokens y verifica que estén organizados de acuerdo con la gramática del lenguaje. Construye el árbol de sintaxis abstracta (AST), que representa la estructura del programa, y reporta errores sintácticos.

**Entrada:** tokens.  
**Salida:** AST y errores sintácticos.

### Fase 3 — Análisis semántico (`semantico.py`)

Recorre el AST y verifica que el programa tenga sentido semántico. Gestiona la tabla de símbolos y los ámbitos; comprueba declaraciones, usos de identificadores, tipos, parámetros, llamadas a funciones y reglas de retorno.

**Entrada:** AST.  
**Salida:** tabla de símbolos y errores semánticos.

### Fase 4 — Generación de código (`intermedio.py` y `mips.py`)

Se divide en dos partes:

- **Fase 4A — Código intermedio:** convierte el AST validado en cuádruplos, utilizando temporales y etiquetas para expresar operaciones, condiciones, ciclos, llamadas y retornos.
- **Fase 4B — Código objetivo:** traduce los cuádruplos a ensamblador MIPS, incluyendo instrucciones, saltos, manejo de funciones y operaciones de entrada/salida soportadas.

**Entrada:** AST validado.  
**Salida:** cuádruplos y archivo ensamblador `.asm`.

### Flujo general

```text
Código fuente
     │
     ▼
Fase 1: Análisis léxico
     │ Tokens
     ▼
Fase 2: Análisis sintáctico
     │ AST
     ▼
Fase 3: Análisis semántico
     │ AST validado + tabla de símbolos
     ▼
Fase 4A: Código intermedio (cuádruplos)
     │
     ▼
Fase 4B: Generación MIPS
     │ Archivo .asm
     ▼
MARS: Assemble y Go
```

---

## 8. Ejecutar las pruebas

Desde la raíz del proyecto:

```powershell
python tests/run_regression.py
```

Las pruebas de regresión permiten comprobar los casos preparados para el compilador, incluyendo análisis y generación de código. Para validar el resultado final MIPS, abre el `.asm` generado en MARS y ejecútalo.

---

## 9. Características del lenguaje implementado

- Tipos numéricos `int` y `float`.
- Variables globales y locales.
- Funciones con parámetros y retorno `int`, `float` o `void`.
- Asignaciones y operaciones aritméticas `+`, `-`, `*`, `/`.
- Comparaciones `<`, `>`, `<=`, `>=`, `==`, `!=`.
- Menos unario.
- Estructuras `if` / `else`, `while` y `for`.
- Bloques y ámbitos anidados.
- Llamadas a funciones y recursividad.
- Literales booleanos `true` y `false` (representados como 1 y 0).
- Literales de cadena, concatenación `+`, comparación de cadenas `==` / `!=` y función predefinida `imprimir(...)`.
- Conversión implícita de `int` a `float` en asignaciones, argumentos, retornos y operaciones mixtas.
- Inicialización por defecto: `int` a 0 y `float` a 0.0.

## 10. Limitaciones conocidas

- No se implementan `break` ni `continue`.
- No se admiten variables de tipo `string`; las cadenas se manejan como literales y expresiones.
- Las condiciones deben ser numéricas.
- Se requiere una función `main` sin parámetros para generar código.
- El análisis semántico verifica retornos garantizados en funciones no-`void` según las reglas implementadas.
- La compatibilidad de instrucciones generadas con el simulador debe verificarse en MARS 4.5; no todos los simuladores web soportan necesariamente las mismas instrucciones o extensiones.



## Ejecutar desde la carpeta del proyecto

 terminal de VS Code: 

```primera  fase.
python main.py tests/caso_valido.txt           --- muestra los tokens 
python main.py tests\caso_error.txt --tokens
```

Mostrar tokens y AST: 

```fase 2.
python main.py tests\sintactico_valido.txt --ast
python main.py tests\sintactico_error.txt --ast


```
fase3
python main.py tests\semantico_valido.txt
python main.py tests\semantico_error.txt
Mostrar código intermedio: 

```fase4 -- intermedio
python main.py tests/fase4_demo.txt --cuadruplos

```

Generar MIPS: 

```
python main.py tests/fase4_demo.txt --asm
```

Generar IR y ASM en la misma ejecución: 

```powershell
python main.py tests/fase4_demo.txt --cuadruplos --asm
```

Para especificar el archivo de salida: 

```powershell
python main.py tests/fase4_demo.txt --asm -o programa.asm
```
----------------------------------------------------------------------------------------------------
Rubricas
python main.py tests\caso_recursion.txt --cuadruplos --asm -o tests\caso_recursion.asm
python main.py tests\casovalidoPromedio.txt --cuadruplos --asm -o tests\casovalidoPromedio.asm   (rubrica)

python main.py tests\caso_recursion.txt --cuadruplos --asm
python main.py tests\caso_recursion.txt   

python main.py tests\Caso_error_division.txt --cuadruplos --asm
python main.py tests\Caso_error_division.txt

----------------------------------------------------------------------------------------------------------
https://useotools.com/mips-simulator ----> usar para copilar mars