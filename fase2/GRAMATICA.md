# Gramática del lenguaje (Fase 2)

Gramática libre de contexto en notación EBNF. Cada regla corresponde a un método
de la clase `Parser` en `sintactico.py`. Los símbolos entre comillas son terminales
(lexemas) y `ID`, `INT`, `FLOAT` y `STRING` son los tokens `ID`, `INT_LITERAL`,
`FLOAT_LITERAL` y `STRING_LITERAL` del analizador léxico.

La recursividad izquierda se eliminó con repeticiones `( ... )*` de EBNF, que en
el parser son ciclos `while`.

## Sentencias

```
programa       → sentencia* EOF
sentencia      → declaracion
               | if
               | while
               | return
               | bloque
               | expresion ';'
declaracion    → tipo ID ( '(' parametros? ')' bloque      // función
                         | ( '=' expresion )? ';' )          // variable
tipo           → 'int' | 'float' | 'void'                   // 'void' solo en funciones
parametros     → parametro ( ',' parametro )*
parametro      → ( 'int' | 'float' ) ID
bloque         → '{' sentencia* '}'
if             → 'if' '(' expresion ')' sentencia ( 'else' sentencia )?
while          → 'while' '(' expresion ')' sentencia
return         → 'return' expresion? ';'
```

El `else` se asocia con el `if` más cercano (se resuelve así la ambigüedad del
else colgante).

## Expresiones (de menor a mayor precedencia)

```
expresion      → asignacion
asignacion     → ID '=' asignacion | igualdad               // asocia por la derecha
igualdad       → relacional ( ( '==' | '!=' ) relacional )*
relacional     → aditiva ( ( '<' | '>' | '<=' | '>=' ) aditiva )*
aditiva        → multiplicativa ( ( '+' | '-' ) multiplicativa )*
multiplicativa → unaria ( ( '*' | '/' ) unaria )*
unaria         → '-' unaria | primaria
primaria       → INT | FLOAT | STRING | 'true' | 'false'
               | ID
               | ID '(' ( expresion ( ',' expresion )* )? ')'   // llamada
               | '(' expresion ')'
```

## Cómo decide el parser (un solo token de anticipación)

| Si el token actual es... | Regla |
|---|---|
| `if` | if |
| `while` | while |
| `return` | return |
| `{` | bloque |
| `int`, `float`, `void` | declaracion |
| `ID`, literal, `true`, `false`, `(`, `-` | `expresion ';'` |

Dentro de `asignacion`, un `ID` seguido de `=` es una asignación; en cualquier
otro caso se sigue con `igualdad`. Dentro de `primaria`, un `ID` seguido de `(`
es una llamada.

## Reglas que se revisan al analizar

- Una variable no puede ser de tipo `void`.
- Los parámetros solo pueden ser `int` o `float`.
- El lado izquierdo de una asignación debe ser una variable.
- No se permite declarar una función dentro de un bloque (se reporta, pero el
  análisis continúa).

## Recuperación de errores (modo pánico)

Al detectar un error se descartan tokens hasta un punto seguro: justo después de
un `;`, antes del inicio de otra sentencia (`int`, `float`, `void`, `if`, `while`,
`return`, `{`) o antes de un `}`. Así se reportan todos los errores en una sola
ejecución.
