# Gramática del lenguaje

## 1. Gramática (EBNF)

Notación: `*` = cero o más veces, `?` = opcional, `|` = alternativa.
Los terminales van entre comillas o en MAYÚSCULAS (tipos de token del lexer).

```
sentencia_while -> 'while' '(' expresion ')' sentencia
aditiva         -> termino (('+' | '-') termino)*
```

Pendiente de completar: programa, sentencias, declaraciones, if, for,
return, funciones, llamadas y el resto de niveles de expresiones.

## 2. Precedencia y asociatividad de operadores

De menor a mayor precedencia:

| Nivel | Operadores | Asociatividad |
|-------|------------|---------------|
| 1     | `=`        | derecha       |
| 2     | `+` `-`    | izquierda     |
| 3     | `*` `/`    | izquierda     |

Pendiente de completar: operadores relacionales, de igualdad y menos unario.

## 3. Recuperación de errores

Cuando el parser encuentra un error, lo reporta con su línea y columna, y
luego descarta tokens hasta encontrar un `;` o una `}`. Desde ahí continúa
analizando, para poder reportar varios errores en una sola ejecución.
