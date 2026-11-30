# Gramática del lenguaje — Fase 2

Este documento describe la gramática que reconoce el parser implementado en `sintactico.py`. Está expresada en EBNF y sus reglas corresponden a los métodos de la clase `Parser`.

Los terminales se escriben entre comillas. `ID`, `INT_LITERAL`, `FLOAT_LITERAL` y `STRING_LITERAL` representan los tokens producidos por el analizador léxico. `EOF` indica el fin del archivo.

> Esta gramática describe la estructura sintáctica aceptada. Algunas restricciones adicionales (tipos, declaraciones, ámbitos y retornos) se verifican en el análisis semántico.

---

## 1. Programa y sentencias

El parser permite sentencias tanto en el nivel global como dentro de bloques.

```ebnf
programa       ::= sentencia* EOF

sentencia      ::= declaracion
                 | sentencia_if
                 | sentencia_while
                 | sentencia_for
                 | sentencia_return
                 | bloque
                 | expresion ";"
```

### Declaraciones

Una declaración puede ser una función o una variable. Las funciones requieren un bloque como cuerpo.

```ebnf
declaracion    ::= tipo ID ( "(" parametros? ")" bloque
                            | ( "=" expresion )? ";" )

tipo           ::= "int" | "float" | "void"

parametros     ::= parametro ( "," parametro )*

parametro      ::= ( "int" | "float" ) ID
```

**Restricciones del parser:**
- Las variables solo pueden declararse como `int` o `float`; una declaración de variable `void` genera un error sintáctico.
- Los parámetros solo admiten `int` o `float`.
- Las funciones se declaran con un tipo de retorno (`int`, `float` o `void`), nombre, lista opcional de parámetros y cuerpo en bloque.
- Si se encuentra una declaración de función dentro de un bloque, el parser registra un error, pero continúa analizando la declaración para facilitar la recuperación.

### Bloques

```ebnf
bloque         ::= "{" sentencia* "}"
```

Los bloques pueden contener declaraciones, estructuras de control, retornos, otros bloques y sentencias de expresión.

---

## 2. Estructuras de control

```ebnf
sentencia_if   ::= "if" "(" expresion ")" sentencia
                    ( "else" sentencia )?

sentencia_while ::= "while" "(" expresion ")" sentencia

sentencia_for  ::= "for" "(" inicio_for? ";" condicion_for? ";"
                    paso_for? ")" sentencia

inicio_for     ::= declaracion_variable | expresion

declaracion_variable ::= ( "int" | "float" ) ID
                         ( "=" expresion )? ";"

condicion_for  ::= expresion

paso_for      ::= expresion

sentencia_return ::= "return" expresion? ";"
```

### Detalles del `for`

El `for` permite omitir cualquiera de sus tres componentes (inicialización, condición y paso).

Ejemplos válidos sintácticamente:

```c
for (int i = 0; i < 10; i = i + 1) {
    imprimir(i);
}

for (;;) {
    imprimir(1);
}

for (int i = 0; i < 10;) {
    imprimir(i);
}

for (; i < 10; i = i + 1) {
    imprimir(i);
}
```

La declaración de variable en el inicializador del `for` es válida y su ámbito se gestiona en el análisis semántico.

El `else` se asocia con el `if` más cercano que todavía no tenga un `else`, según el comportamiento del parser descendente.

---

## 3. Expresiones

Las expresiones se analizan con niveles de precedencia, de menor a mayor. Los niveles binarios se asocian por la izquierda, excepto la asignación, que se asocia por la derecha.

```ebnf
expresion      ::= asignacion

asignacion     ::= ID "=" asignacion
                 | igualdad

igualdad       ::= relacional ( ( "==" | "!=" ) relacional )*

relacional     ::= aditiva ( ( "<" | ">" | "<=" | ">=" ) aditiva )*

aditiva        ::= multiplicativa ( ( "+" | "-" ) multiplicativa )*

multiplicativa ::= unaria ( ( "*" | "/" ) unaria )*

unaria         ::= "-" unaria
                 | primaria

primaria       ::= INT_LITERAL
                 | FLOAT_LITERAL
                 | STRING_LITERAL
                 | "true"
                 | "false"
                 | ID
                 | llamada
                 | "(" expresion ")"

llamada        ::= ID "(" argumentos? ")"

argumentos     ::= expresion ( "," expresion )*
```

### Precedencia de operadores

De menor a mayor:

1. Asignación: `=`
2. Igualdad: `==`, `!=`
3. Relacionales: `<`, `>`, `<=`, `>=`
4. Aditivos: `+`, `-`
5. Multiplicativos: `*`, `/`
6. Unario: `-`

Ejemplo:

```c
int resultado = 2 + 3 * 4;
```

Se analiza como:

```c
int resultado = 2 + (3 * 4);
```

### Asociatividad

- Asignación: por la derecha. Por ejemplo, `a = b = 3` equivale a `a = (b = 3)`.
- Operadores binarios de igualdad, relación, suma, resta, multiplicación y división: por la izquierda. Por ejemplo, `a - b - c` equivale a `(a - b) - c`.

### Asignaciones

El lado izquierdo de la asignación debe ser un identificador (`ID`). Formas como `5 = x;` o `(a + b) = 3;` no son válidas.

---

## 4. Decisión de sentencias (anticipación)

El parser utiliza el token actual para decidir qué regla aplicar.

| Token actual | Regla seleccionada |
|---|---|
| `if` | Sentencia `if` |
| `while` | Sentencia `while` |
| `for` | Sentencia `for` |
| `return` | Sentencia `return` |
| `{` | Bloque |
| `int`, `float`, `void` | Declaración |
| `ID`, literal, `true`, `false`, `(`, `-` | Sentencia de expresión |

En expresiones:
- Un `ID` seguido de `=` inicia una asignación.
- Un `ID` seguido de `(` es una llamada.
- Un `ID` sin esos tokens posteriores se interpreta como identificador/expresión.

---

## 5. Restricciones y características no admitidas

Estas restricciones corresponden al parser o al lenguaje documentado:

- No se implementan `break` ni `continue`.
- No se admiten declaraciones de variables de tipo `void`.
- Los parámetros solo pueden ser `int` o `float`.
- No se permiten declaraciones de funciones dentro de bloques; se reporta el error y el parser continúa.
- El lado izquierdo de una asignación debe ser un identificador.
- No se incluyen operadores lógicos (`&&`, `||`, `!`), incremento/decremento (`++`, `--`), asignaciones compuestas (`+=`, `-=`), arreglos ni declaraciones múltiples separadas por coma.
- La gramática permite sentencias en el nivel global (`programa ::= sentencia* EOF`); las restricciones para compilar/ejecutar un programa, como la presencia de `main`, se verifican en fases posteriores.

---

## 6. Recuperación de errores sintácticos

El parser emplea una estrategia de recuperación de errores conocida como **modo pánico**.

Cuando ocurre un error sintáctico, descarta tokens hasta encontrar un punto de sincronización:

- después de un punto y coma `;`;
- antes de una sentencia que comienza con `int`, `float`, `void`, `if`, `while`, `for`, `return` o `{`;
- antes de un cierre de bloque `}` (el cierre se conserva para que lo consuma el bloque que lo abrió).

Para evitar quedarse atrapado en un ciclo, el parser avanza al menos un token cuando el error ocurre sin que se haya consumido ninguno, excepto cuando debe conservar el `}` de un bloque abierto.

La recuperación permite intentar reportar varios errores en una sola ejecución. Como los identificadores y otros inicios de expresión no forman parte de la lista de sincronización, en ciertos casos puede descartarse parte de una sentencia de expresión que venga después del error.

---

## 7. Relación con las fases del compilador

| Fase | Módulo | Responsabilidad |
|---|---|---|
| 1. Análisis léxico | `lexer.py` | Convertir el código fuente en tokens y reportar errores léxicos. |
| 2. Análisis sintáctico | `sintactico.py` | Validar la estructura de los tokens y construir el AST. |
| 3. Análisis semántico | `semantico.py` | Verificar tipos, declaraciones, ámbitos, llamadas y retornos. |
| 4A. Código intermedio | `intermedio.py` | Generar cuádruplos a partir del AST validado. |
| 4B. Código objetivo | `mips.py` | Traducir el código intermedio a ensamblador MIPS. |

El parser construye el AST; las comprobaciones de tipos, compatibilidad entre expresiones, existencia de identificadores, parámetros/argumentos y retornos corresponden principalmente al análisis semántico.
