"""
MÓDULO: sintactico.py
PROYECTO FINAL: COMPILADORES - FASE 2

Analizador Sintáctico Descendente Recursivo. Cada regla de la gramática
(ver GRAMATICA.md) corresponde a un método de la clase Parser.

"""

from typing import List, Optional, Tuple

from lexer import Token

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================
#define cada nodo del arbol de sintactico abstracto, ej:  x+5 el parce crea un nodo kids= opbinario
# value='+' un nodo id =x y uno nodo entero = 5
class ASTNode:
    """Nodo del Árbol de Sintaxis Abstracta (AST)."""

    def __init__(self, kind: str, value: Optional[str] = None,
                 children: Optional[List['ASTNode']] = None, line: int = 0, column: int = 0):
        self.kind = kind            # Tipo de nodo: 'Programa', 'If', 'OpBinaria', ...
        self.value = value          # Dato asociado: nombre, operador, literal...
        self.children = children or []
        self.line = line            # Posición del token de origen (ver  Fase 3)
        self.column = column

        # prety : metodo recursivo que dibuja el arbol con caracteres para representarlo en consola

    def pretty(self, prefix: str = "", is_last: bool = True, is_root: bool = True) -> str:
        """Devuelve el árbol como texto con sangría."""
        label = self.kind if self.value is None else f"{self.kind}: {self.value}"
        if is_root:
            lines, child_prefix = [label], ""
        else:
            lines = [prefix + ("└── " if is_last else "├── ") + label]
            child_prefix = prefix + ("    " if is_last else "│   ")
        for i, child in enumerate(self.children):
            lines.append(child.pretty(child_prefix, i == len(self.children) - 1, False))
        return "\n".join(lines)


class ParseError(Exception): #excepcion personalizada,cuando el parce encuentra un token que no cumple 
                            #con la gramatica  lanza excepciones y activa la recupercion de errores
    """Error sintáctico detectado (se lanza para abortar la regla actual)."""

    def __init__(self, message: str, line: int, column: int):
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column

# ==============================================================================
# 2. CONSTANTES DE LA GRAMÁTICA
# ==============================================================================

# Operadores, delimitadores y palabras reservadas se comparan por su LEXEMA
# (token.value) con self.check(...), así no importa cómo se llamen sus tipos
# en el lexer. Identificadores y literales se comparan por su TIPO.
LITERALS = {'INT_LITERAL': 'Entero', 'FLOAT_LITERAL': 'Flotante', 'STRING_LITERAL': 'Cadena'}# traduce el nombre del token que viene del lexer.py

TYPES = {'int', 'float', 'void'}        # tipos de retorno de una función
VAR_TYPES = {'int', 'float'}            # tipos de una variable o de un parámetro


# Tokens con los que puede iniciar una sentencia: son los puntos de
# sincronización de la recuperación de errores. No se incluye ID a propósito:
# aparece en medio de las expresiones y detendría la recuperación demasiado pronto.
STATEMENT_START = {'int', 'float', 'void', 'if', 'while', 'for', 'return', '{'}

# Operadores por nivel de precedencia (de menor a mayor prioridad)
EQUALITY_OPS = ('==', '!=')
RELATIONAL_OPS = ('<', '>', '<=', '>=')
ADDITIVE_OPS = ('+', '-')
MULTIPLICATIVE_OPS = ('*', '/')

# ==============================================================================
# 3. CLASE PRINCIPAL DEL ANALIZADOR SINTÁCTICO
# ==============================================================================
#inicializacion y herramientas de navegacion del parce
class Parser:
    """
    Analizador Sintáctico (Parser) descendente recursivo.
    Transforma una lista de Tokens en un AST y una lista de Errores Sintácticos.

    cada regla de la gramática (GRAMATICA.md) es un método.
    Un método consume los tokens de su construcción y retorna un ASTNode;
    si encuentra un token inesperado lanza un ParseError (ver self.expect).
    """

    def __init__(self, tokens: List[Token]):#guarda la  lista de token ficticio (EOF) al final para no salirse del rango
        # Se agrega un token EOF para no tener que revisar el fin de la lista.
        last = tokens[-1] if tokens else Token('EOF', '', 1, 0)
        eof = Token('EOF', '', last.line, last.column + len(last.value))
        self.tokens = list(tokens) + [eof]
        self.pos = 0
        self.errors: List[ParseError] = []
        self.block_depth = 0        # cuántos bloques '{' están abiertos en este momento

    # --------------------------------------------------------------------------
    # Utilidades
    # --------------------------------------------------------------------------

    @property
    def current(self) -> Token: # mira el token actual sin consumirlo
        return self.tokens[self.pos]

    def peek(self, k: int = 1) -> Token: # mira el token siguiente sin avanzar
        """Mira k tokens adelante sin consumirlos (lookahead)."""
        return self.tokens[min(self.pos + k, len(self.tokens) - 1)]

    def check(self, *values: str) -> bool: # pregunta si el token actual  es algunos de estos simbolos o palabra clave
        """¿El token actual es alguno de estos lexemas? (no aplica a ID ni literales)"""
        tok = self.current
        return tok.type not in ('ID', 'EOF') and tok.type not in LITERALS and tok.value in values

    def at_end(self) -> bool:
        return self.current.type == 'EOF'

    def advance(self) -> Token: #devuelve el token actual y mueve pos un paso adelante
        tok = self.current
        if not self.at_end():
            self.pos += 1
        return tok

    @staticmethod
    def describe(tok: Token) -> str:
        return "fin de archivo" if tok.type == 'EOF' else f"'{tok.value}'"

    def error(self, message: str, tok: Optional[Token] = None) -> ParseError:
        tok = tok or self.current
        return ParseError(message, tok.line, tok.column)

    def expect(self, value: str, context: str = "") -> Token: #guardian de la sintaxis , si coincide con value lo consume 
        """Consume el lexema esperado o lanza un ParseError."""
        if self.check(value):
            return self.advance()
        msg = f"Se esperaba '{value}'{' ' + context if context else ''} pero se encontró {self.describe(self.current)}"
        # Para ';' y ')' faltantes se señala justo después del token anterior,
        # que es donde el programador olvidó escribirlo.
        if value in (';', ')') and self.pos > 0:
            prev = self.tokens[self.pos - 1]
            raise ParseError(msg, prev.line, prev.column + len(prev.value))
        raise self.error(msg)

    def expect_id(self, context: str = "") -> Token:
        if self.current.type == 'ID':
            return self.advance()
        raise self.error(f"Se esperaba un identificador{' ' + context if context else ''} "
                         f"pero se encontró {self.describe(self.current)}")

    def starts_expression(self) -> bool:
        """¿El token actual puede iniciar una expresión?"""
        tok = self.current
        return tok.type == 'ID' or tok.type in LITERALS or self.check('(', '-', 'true', 'false')

    # --------------------------------------------------------------------------
    # Recuperación de errores
    # --------------------------------------------------------------------------

    def synchronize(self, start: Optional[int] = None): #modo panico,si encuentra un error en linea 3 no querremos que reporte 50 errores
        """
        Recuperación en Modo Pánico: descarta tokens hasta un punto seguro.

        'start' es la posición donde comenzó la sentencia que falló. Se avanza
        al menos un token si la sentencia no consumió ninguno (así nunca hay un
        ciclo infinito), y después se descarta hasta llegar a un punto seguro:
          - justo después de un ';'
          - antes del inicio de otra sentencia (int, float, void, if, while, for, return, '{')
          - antes de un '}' (el cierre del bloque se deja para quien lo abrió)
        """
        if start is None:
            start = self.pos
        # Si no se consumió nada, se descarta el token que causó el error,
        # salvo que sea el '}' que cierra un bloque abierto.
        if self.pos == start and not self.at_end():
            if not (self.block_depth > 0 and self.check('}')):
                self.advance()
        while not self.at_end():
            if self.pos > 0 and self.tokens[self.pos - 1].value == ';':
                return
            if self.check(*STATEMENT_START) or self.check('}'):
                return
            self.advance()

    # --------------------------------------------------------------------------
    # programa -> sentencia* EOF
    # --------------------------------------------------------------------------

    def parse(self) -> Tuple[ASTNode, List[ParseError]]: # metodo principal que se llamda desde el main crea el nodo raiz
        """Analiza el programa completo y retorna (AST, errores)."""
        program = ASTNode('Programa') # y va llamando  a statement() en bucles hasta llegar EOF
        while not self.at_end():
            start = self.pos
            try:
                program.children.append(self.statement())
            except ParseError as e: #lo guarda en self.error y llama sinchronize
                self.errors.append(e)
                self.synchronize(start)
        return program, self.errors

    # --------------------------------------------------------------------------
    # Sentencias  y declaraciones
    # --------------------------------------------------------------------------

    def statement(self) -> ASTNode: #actua como distribuidor,mira el primer token de la 
        #instruccion y decide a quien llamar
        """sentencia -> declaracion | if | while | for | return | bloque | expresion ';'"""
        if self.check('if'):
            return self.if_statement()
        if self.check('while'):
            return self.while_statement()
        if self.check('for'):
            return self.for_statement()
        if self.check('return'):
            return self.return_statement()
        if self.check('{'):
            return self.block("para abrir el bloque")
        if self.check(*TYPES):
            return self.declaration()
        if self.starts_expression():
            node = self.expression()            # asignación o llamada a función
            self.expect(';', "al final de la sentencia")
            return node
        raise self.error(f"Sentencia no válida: se encontró {self.describe(self.current)}")



    def declaration(self) -> ASTNode: #tanto  una variable comom una funcion si  hay '()' sabe que es una funcion
        """declaracion -> tipo ID ( '(' parametros? ')' bloque | ('=' expresion)? ';' )"""
        type_tok = self.advance()                               # consume int | float | void
        name_tok = self.expect_id("después del tipo")
        if self.check('('):
            return self.function_declaration(type_tok, name_tok)
        if type_tok.value not in VAR_TYPES:
            raise self.error("Una variable no puede ser de tipo 'void'", type_tok)
        children = [ASTNode('Tipo', type_tok.value, line=type_tok.line, column=type_tok.column)]
        if self.check('='):
            eq = self.advance()
            children.append(ASTNode('Inicializador', children=[self.expression()],
                                    line=eq.line, column=eq.column))
        self.expect(';', "al final de la declaración")
        return ASTNode('DeclVariable', name_tok.value, children, name_tok.line, name_tok.column)

    

    def function_declaration(self, type_tok: Token, name_tok: Token) -> ASTNode:
        """funcion -> tipo ID '(' parametros? ')' bloque   (ya se consumieron tipo e ID)"""
        if self.block_depth > 0:# significa que intentaron declarar una funcion dentro de otra funcion
            # Error no fatal: se registra y se sigue analizando la función completa,
            # así no se producen errores en cadena.
            self.errors.append(self.error("No se permite declarar funciones dentro de un bloque", name_tok))
        self.advance()                                          # consume '('
        params = ASTNode('Parametros', line=name_tok.line, column=name_tok.column)
        if not self.check(')'):
            params.children.append(self.parameter())
            while self.check(','):
                self.advance()
                params.children.append(self.parameter())
        self.expect(')', "al cerrar los parámetros")
        body = self.block("para abrir el cuerpo de la función")
        return ASTNode('DeclFuncion', name_tok.value,
                       [ASTNode('Tipo', type_tok.value, line=type_tok.line, column=type_tok.column),
                        params, body],
                       name_tok.line, name_tok.column)

    def parameter(self) -> ASTNode:
        """parametro -> ('int' | 'float') ID"""
        if not self.check(*VAR_TYPES):
            raise self.error(f"Se esperaba un tipo ('int' o 'float') en el parámetro "
                             f"pero se encontró {self.describe(self.current)}")
        type_tok = self.advance()
        name_tok = self.expect_id("en el parámetro")
        return ASTNode('Parametro', name_tok.value,
                       [ASTNode('Tipo', type_tok.value, line=type_tok.line, column=type_tok.column)],
                       name_tok.line, name_tok.column)

    def block(self, context: str = "") -> ASTNode:#aumenta '{'block_depth y disminuye en  finally al salir '}'
        """bloque -> '{' sentencia* '}'"""
        open_tok = self.expect('{', context)
        node = ASTNode('Bloque', line=open_tok.line, column=open_tok.column)
        self.block_depth += 1
        try:
            # Los errores dentro del bloque se recuperan aquí mismo, para que
            # un error no arrastre al resto del programa.
            while not self.check('}') and not self.at_end():
                start = self.pos
                try:
                    node.children.append(self.statement())
                except ParseError as e:
                    self.errors.append(e)
                    self.synchronize(start)
        finally:
            self.block_depth -= 1
        if self.at_end():
            raise self.error(f"Falta '}}' para cerrar el bloque abierto en la línea {open_tok.line}")
        self.advance()                                          # consume '}'
        return node

    # ---------- REGLA DE EJEMPLO  estructura de control ----------
    def if_statement(self) -> ASTNode: # lee if expresion ,sentencia , 
        """if -> 'if' '(' expresion ')' sentencia ('else' sentencia)?""" # si aparece sentencia lee la rama sino
        tok = self.advance()                                    # consume 'if'
        self.expect('(', "después de 'if'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'if'")
        children = [ASTNode('Condicion', children=[cond]),
                    ASTNode('Entonces', children=[self.statement()])]
        if self.check('else'):            # el else se asocia con el if más cercano
            self.advance()
            children.append(ASTNode('SiNo', children=[self.statement()]))
        return ASTNode('If', children=children, line=tok.line, column=tok.column)

    def while_statement(self) -> ASTNode: # lee while  expresion ,sentencia  y empaqueta ambos nodo ,(condicion y cuerpo)
        """while -> 'while' '(' expresion ')' sentencia"""
        tok = self.advance()                                    # consume 'while'
        self.expect('(', "después de 'while'")
        cond = self.expression()
        self.expect(')', "al cerrar la condición del 'while'")
        body = self.statement()
        return ASTNode('While', children=[ASTNode('Condicion', children=[cond]),
                                          ASTNode('Cuerpo', children=[body])],
                       line=tok.line, column=tok.column)

    def for_statement(self) -> ASTNode: #soporta partes opconales como for
        """for -> '(' inicio? ';' condicion? ';' paso? ')' sentencia."""
        tok = self.advance()
        self.expect('(', "después de 'for'")
        children = []
        # Inicio: declaración o expresión opcional. La declaración consume su ';'.
        if not self.check(';'):
            if self.check('int', 'float'):
                init = self.declaration()
            else:
                init = self.expression()
                self.expect(';', "después del inicio del 'for'")
            children.append(ASTNode('Inicio', children=[init], line=tok.line, column=tok.column))
        else:
            self.advance()
        # Condición opcional.
        if not self.check(';'):
            cond = self.expression()
            children.append(ASTNode('Condicion', children=[cond], line=cond.line, column=cond.column))
        self.expect(';', "después de la condición del 'for'")
        # Paso opcional.
        if not self.check(')'):
            step = self.expression()
            children.append(ASTNode('Paso', children=[step], line=step.line, column=step.column))
        self.expect(')', "al cerrar el 'for'")
        body = self.statement()
        children.append(ASTNode('Cuerpo', children=[body], line=body.line, column=body.column))
        return ASTNode('For', children=children, line=tok.line, column=tok.column)

    def return_statement(self) -> ASTNode: # permite  return (para funcion void) o return expresion
        """return -> 'return' expresion? ';'"""
        tok = self.advance()                                    # consume 'return'
        children = []
        if not self.check(';'):
            children.append(self.expression())
        self.expect(';', "después de 'return'")
        return ASTNode('Return', children=children, line=tok.line, column=tok.column)

    # --------------------------------------------------------------------------
    # Expresiones  y procedencia de operadores(de menor a mayor precedencia)
    # --------------------------------------------------------------------------

    def expression(self) -> ASTNode:
        """expresion -> asignacion"""
        return self.assignment()

    def assignment(self) -> ASTNode: #prioridad mas baja  revisa si hay  un ID seguido de = (op_asignacion)
        """asignacion -> ID '=' asignacion | igualdad"""
        if self.current.type == 'ID' and self.peek().type == 'OP_ASSIGN':
            name_tok = self.advance()                           # consume el ID
            self.advance()                                      # consume '='
            value = self.assignment()                           # asocia por la derecha: a = b = 3
            return ASTNode('Asignacion', name_tok.value, [value], name_tok.line, name_tok.column)
        left = self.equality()
        if self.check('='):
            raise self.error("El lado izquierdo de una asignación debe ser una variable")
        return left

    def binary_level(self, next_level, operators) -> ASTNode: #funcion reutilizable  para todos los operadores binarios
     #gracias al bucle while agrupa de izquierda a derecha
        """nivel -> siguiente (operador siguiente)*   (asocia por la izquierda)"""
        left = next_level()
        while self.check(*operators):
            op = self.advance()
            right = next_level()
            left = ASTNode('OpBinaria', op.value, [left, right], op.line, op.column)
        return left

    def equality(self) -> ASTNode:
        """igualdad -> relacional (('==' | '!=') relacional)*"""
        return self.binary_level(self.relational, EQUALITY_OPS)

    def relational(self) -> ASTNode:
        """relacional -> aditiva (('<' | '>' | '<=' | '>=') aditiva)*"""
        return self.binary_level(self.additive, RELATIONAL_OPS)

    def additive(self) -> ASTNode:
        """aditiva -> multiplicativa (('+' | '-') multiplicativa)*"""
        return self.binary_level(self.multiplicative, ADDITIVE_OPS)

    def multiplicative(self) -> ASTNode:
        """multiplicativa -> unaria (('*' | '/') unaria)*"""
        return self.binary_level(self.unary, MULTIPLICATIVE_OPS)

    def unary(self) -> ASTNode: # maneja numeros negativo
        """unaria -> '-' unaria | primaria"""
        if self.check('-'):
            op = self.advance()
            return ASTNode('OpUnaria', op.value, [self.unary()], op.line, op.column)
        return self.primary()

    def primary(self) -> ASTNode: # base de cualquier expresion,numero cadena,true,false
        """primaria -> literal | 'true' | 'false' | ID | ID '(' argumentos? ')' | '(' expresion ')'"""
        tok = self.current
        if tok.type in LITERALS:
            self.advance()
            return ASTNode(LITERALS[tok.type], tok.value, line=tok.line, column=tok.column)
        if self.check('true', 'false'):
            self.advance()
            return ASTNode('Booleano', tok.value, line=tok.line, column=tok.column)
        if tok.type == 'ID':
            self.advance()
            if self.check('('):
                return self.call(tok)
            return ASTNode('Id', tok.value, line=tok.line, column=tok.column)
        if self.check('('):
            self.advance()
            inner = self.expression()
            self.expect(')', "al cerrar la expresión entre paréntesis")
            return inner
        raise self.error(f"Se esperaba una expresión pero se encontró {self.describe(tok)}")

    def call(self, name_tok: Token) -> ASTNode:
        """llamada -> ID '(' (expresion (',' expresion)*)? ')'   (ya se consumió el ID)"""
        self.advance()                                          # consume '('
        args = []
        if not self.check(')'):
            args.append(self.expression())
            while self.check(','):
                self.advance()
                args.append(self.expression())
        self.expect(')', f"al cerrar la llamada a '{name_tok.value}'")
        return ASTNode('Llamada', name_tok.value, args, name_tok.line, name_tok.column)
