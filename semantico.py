"""
MÓDULO: semantico.py
PROYECTO FINAL: COMPILADORES - FASE 3

Analizador Semántico: recorre el AST de la Fase 2 con un método visit_<Tipo>
por cada tipo de nodo, mantiene una Tabla de Símbolos con ámbitos anidados y
verifica tipos, declaraciones, llamadas y returns.
"""

from typing import Dict, List, NamedTuple, Optional, Tuple

from sintactico import ASTNode

# ==============================================================================
# 1. ESTRUCTURAS DE DATOS
# ==============================================================================

class Symbol(NamedTuple):# guarda la informacion de cada identificador valido:nombre,categoria (variable,paramatro,funcion)
    """Entrada de la Tabla de Símbolos."""
    name: str
    category: str                   # 'variable', 'parametro' o 'funcion'
    type: str                       # tipo de la variable o tipo de retorno de la función
    scope: str                      # nombre del ámbito donde se declaró
    line: int
    params: Tuple[str, ...] = ()    # solo funciones: tipos de los parámetros
    variadic: bool = False          # solo funciones predefinidas como imprimir(...)

    def type_label(self) -> str:
        if self.category == 'funcion':
            return f"{self.type}({', '.join(self.params)})"
        return self.type


class SemanticError(NamedTuple):#estructura que almacena el mensaje de  error  y su 
    #ubicacion mediante  fila ,columna
    message: str
    line: int
    column: int


class SymbolTable:#funciona como una pila donde cada elemeto es  (nombre_ambito,diccionario de simbolo)
    """Pila de ámbitos. Cada ámbito es un diccionario nombre -> Symbol."""

    def __init__(self):
        self.scopes: List[Tuple[str, Dict[str, Symbol]]] = [('global', {})]
        self.all_symbols: List[Symbol] = []     # historial para imprimir la tabla

    @property
    def current_scope(self) -> str:
        return self.scopes[-1][0]

    def open_scope(self, name: str):  #apila ambito al entrar al bloque
        self.scopes.append((name, {}))

    def close_scope(self): # desapila ambito al salir del bloque
        self.scopes.pop()

    def declare(self, symbol: Symbol) -> Optional[Symbol]:# verifica solo el ambito actual
        """Declara en el ámbito actual. Si ya existía ahí, retorna el anterior."""
        current = self.scopes[-1][1]
        if symbol.name in current:                  # redeclaración en el mismo ámbito
            return current[symbol.name]
        current[symbol.name] = symbol
        if symbol.scope != '-':                     # las predefinidas no se listan
            self.all_symbols.append(symbol)
        return None

    def lookup(self, name: str) -> Optional[Symbol]:# recorre la pila de dentro hacia afuera para resolver variabe
        """Busca desde el ámbito actual hacia el global."""
        for _, scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return None

# ==============================================================================
# 2. REGLAS DE TIPOS  asignable y binary_result
# ==============================================================================
#actuan como sentinelas para no encadenar  errores repetitivo,cuando una expresion previa ya fallo
ERROR = 'error'      # tipo de una expresión que ya generó un error (evita cascadas)
NUMERIC = ('int', 'float')


def assignable(target: str, value: str) -> bool: # permite asignar exactamente el mismo tipo o promover un int a un float
    """¿Se puede guardar un valor de tipo 'value' en uno de tipo 'target'?"""
    if target == ERROR or value == ERROR:       # ya se reportó, no repetir
        return True
    return target == value or (target == 'float' and value == 'int')


def binary_result(op: str, left: str, right: str) -> str: # define las reglas de inferencias para operadores  binarios
    """Tipo resultante de una operación binaria, o ERROR si no es válida."""
    if left == ERROR or right == ERROR:
        return ERROR
    if op in ('+', '-', '*', '/'):
        if left in NUMERIC and right in NUMERIC:
            # La división siempre produce float; las demás se promueven a float
            # si algún operando lo es.
            if op == '/' or 'float' in (left, right):
                return 'float'
            return 'int'
        if op == '+' and left == right == 'string':     # concatenación
            return 'string'
        return ERROR
    if op in ('<', '>', '<=', '>='):
        return 'int' if left in NUMERIC and right in NUMERIC else ERROR
    if op in ('==', '!='):
        same = left == right or (left in NUMERIC and right in NUMERIC)
        return 'int' if same else ERROR
    return ERROR

# ==============================================================================
# 3. ANALIZADOR SEMÁNTICO literales y control de flujo
# ==============================================================================

class SemanticAnalyzer:
    """
    Recorre el AST con un método visit_<Tipo> por cada tipo de nodo.
    Los métodos de sentencias no retornan nada; los de expresiones retornan
    el tipo calculado: 'int', 'float', 'string', 'void' o ERROR.

    Tipos de nodo que produce el parser de la Fase 2:
      Programa, DeclFuncion, Parametros, Parametro, DeclVariable, Bloque,
      If, While, For, Return, Asignacion, OpBinaria, OpUnaria, Llamada, Id,
      Entero, Flotante, Cadena, Booleano.
    Nodos auxiliares (se leen desde su padre, no se visitan): Tipo,
    Inicializador, Condicion, Entonces, SiNo, Cuerpo.

    Si falta un método visit_..., el programa se detiene indicando cuál.
    """

    def __init__(self):
        self.table = SymbolTable()
        self.errors: List[SemanticError] = []
        self.current_function: Optional[Symbol] = None   # para validar 'return'
        # Función predefinida: imprimir(...) acepta cualquier cosa y es void.
        self.table.declare(Symbol('imprimir', 'funcion', 'void', '-', 0, variadic=True))

    def error(self, message: str, node: ASTNode):
        self.errors.append(SemanticError(message, node.line, node.column))

    def analyze(self, ast: ASTNode) -> Tuple[SymbolTable, List[SemanticError]]:
        self.visit(ast)
        return self.table, self.errors

    def visit(self, node: ASTNode):
        method = getattr(self, f"visit_{node.kind}", None)
        if method is None:
            raise NotImplementedError(f"TODO: visit_{node.kind}")
        return method(node)

    def visit_children(self, node: ASTNode):
        for child in node.children:
            self.visit(child)

    def visit_expr(self, node: ASTNode) -> str:# se usa cuando el resultado de una expresion,se necesita como valor
        """Visita una expresión que se usa como valor: no puede ser una llamada void."""
        t = self.visit(node)
        if t == 'void':
            self.error(f"La función '{node.value}' es void y no produce un valor", node)
            return ERROR
        return t

    def visit_Programa(self, node: ASTNode):
        self.visit_children(node)

    # ---------- Literales ----------
    def visit_Entero(self, node):
        return 'int'

    def visit_Flotante(self, node):
        return 'float'

    def visit_Cadena(self, node):
        return 'string'

    def visit_Booleano(self, node):
        return 'int'            # true y false se tratan como enteros (1 y 0)

    # ---------- EJEMPLO RESUELTO ----------
    def check_condition(self, cond: ASTNode, keyword: str):
        """Verifica que la condición de if/while/for sea numérica."""
        expr = cond.children[0]
        t = self.visit(expr)
        if t not in NUMERIC and t != ERROR:    # ERROR: ya se reportó, no repetir
            self.error(f"La condición del '{keyword}' debe ser numérica, se encontró '{t}'", expr)

    def visit_If(self, node: ASTNode): #revisa  la condicion con check_condicion y luego visita la sentencia dentro
        """If -> [Condicion, Entonces, SiNo?]"""
        self.check_condition(node.children[0], 'if')
        for branch in node.children[1:]:          # Entonces y SiNo
            self.visit(branch.children[0])

    # ---------- Sentencias ----------
    #bucle,bloques ,variables,funciones y returns
    #-------------------------------------------------------------------------------------------------
    def visit_For(self, node: ASTNode): #abre un ambito temporal y (for o bloque lo cierra en finally)
        """Visita las partes opcionales del for dentro de un ámbito propio."""
        self.table.open_scope('for')
        try:
            for child in node.children[:-1]:
                if child.kind == 'Inicio':
                    self.visit(child.children[0])
                elif child.kind == 'Condicion':
                    self.check_condition(child, 'for')
                elif child.kind == 'Paso':
                    self.visit_expr(child.children[0])
            self.visit(node.children[-1].children[0])
        finally:
            self.table.close_scope()

    def visit_While(self, node: ASTNode):
        """While -> [Condicion, Cuerpo]"""
        self.check_condition(node.children[0], 'while')
        self.visit(node.children[1].children[0])

    def visit_Bloque(self, node: ASTNode):
        self.table.open_scope('bloque')
        try:
            self.visit_children(node)
        finally:
            self.table.close_scope()

    def visit_DeclVariable(self, node: ASTNode):#evalua primero la expresion iniciadora antes de insertar la variable en la tabla
        """DeclVariable (value = nombre) -> [Tipo, Inicializador?]"""
        typ = node.children[0].value
        init = node.children[1].children[0] if len(node.children) > 1 else None
        # Primero se calcula el valor inicial y después se declara la variable,
        # así 'int a = a;' reporta que 'a' no está declarada.
        value_type = self.visit_expr(init) if init is not None else None
        symbol = Symbol(node.value, 'variable', typ, self.table.current_scope, node.line)
        if self.table.declare(symbol) is not None:
            self.error(f"'{node.value}' ya fue declarado en el ámbito '{self.table.current_scope}'", node)
        elif value_type is not None and not assignable(typ, value_type):
            self.error(f"No se puede inicializar '{node.value}' de tipo '{typ}' con '{value_type}'", init)

    @staticmethod
    def guarantees_return(statement: ASTNode) -> bool: #analiza estaticamente si una sentencia garantiza devolver algo
        """True si la sentencia garantiza un return en todas sus rutas."""
        if statement.kind == 'Return':
            return True
        if statement.kind == 'Bloque':
            return any(SemanticAnalyzer.guarantees_return(child) for child in statement.children)
        if statement.kind == 'If':
            if len(statement.children) < 3:
                return False
            then_stmt = statement.children[1].children[0]
            else_stmt = statement.children[2].children[0]
            return SemanticAnalyzer.guarantees_return(then_stmt) and SemanticAnalyzer.guarantees_return(else_stmt)
        if statement.kind == 'For':
            has_condition = any(child.kind == 'Condicion' for child in statement.children[:-1])
            body = statement.children[-1].children[0]
            return not has_condition and SemanticAnalyzer.guarantees_return(body)
        if statement.kind == 'While':
            condition = statement.children[0].children[0]
            body = statement.children[1].children[0]
            return condition.kind == 'Booleano' and condition.value == 'true' and SemanticAnalyzer.guarantees_return(body)
        return False


    def visit_DeclFuncion(self, node: ASTNode): #registra la funciona antes de entrar a su cuerpo para soportar,recursion,guarda y restaura
        """DeclFuncion (value = nombre) -> [Tipo, Parametros, Bloque]"""
        ret_type = node.children[0].value
        params_node, body = node.children[1], node.children[2]
        params = tuple(p.children[0].value for p in params_node.children)
        fn = Symbol(node.value, 'funcion', ret_type, self.table.current_scope, node.line, params)
        # La función se registra ANTES de visitar el cuerpo, para permitir recursión.
        if self.table.declare(fn) is not None:
            self.error(f"La función '{node.value}' ya fue declarada en el ámbito '{self.table.current_scope}'", node)
        old_function = self.current_function
        self.current_function = fn
        self.table.open_scope(f'funcion:{node.value}')
        try:
            for p in params_node.children:
                param = Symbol(p.value, 'parametro', p.children[0].value, self.table.current_scope, p.line)
                if self.table.declare(param) is not None:
                    self.error(f"El parámetro '{p.value}' está repetido en la función '{node.value}'", p)
            for statement in body.children:     # las sentencias comparten el ámbito de la función
                self.visit(statement)
            if ret_type != 'void' and not self.guarantees_return(body):
                self.error(f"La función '{node.value}' no garantiza retornar un valor de tipo '{ret_type}' en todas las rutas", node)
        finally:
            self.table.close_scope()
            self.current_function = old_function

    def visit_Return(self, node: ASTNode):#comprueva que haya una funcion activa,qur void no retorne valor y 
        #funciones no  void retorne algo , que haya sido asignado
        """Return -> [expresion?]"""
        value = node.children[0] if node.children else None
        actual = self.visit_expr(value) if value is not None else 'void'
        fn = self.current_function
        if fn is None:
            self.error("'return' solo puede utilizarse dentro de una función", node)
        elif fn.type == 'void' and value is not None:
            self.error("Una función void no debe retornar un valor", node)
        elif fn.type != 'void' and value is None:
            self.error(f"La función debe retornar un valor de tipo '{fn.type}'", node)
        elif value is not None and not assignable(fn.type, actual):
            self.error(f"Tipo de retorno incompatible: se esperaba '{fn.type}' y se encontró '{actual}'", node)

    # ---------- Expresiones  llamadas  y formateo de palabra ---------
    # --------------------------------------------------------------------------------------------
    def visit_Id(self, node: ASTNode): # buscca el identificado de  la tabla,si no existen reportan  variable no declarada
        symbol = self.table.lookup(node.value)
        if symbol is None:
            self.error(f"Variable '{node.value}' no declarada", node)
            return ERROR
        if symbol.category == 'funcion':
            self.error(f"'{node.value}' es una función, no una variable", node)
            return ERROR
        return symbol.type

    def visit_Asignacion(self, node: ASTNode):# si es una funcion ,impide tratarlo como variable
        """Asignacion (value = nombre de la variable) -> [expresion]"""
        symbol = self.table.lookup(node.value)
        value_type = self.visit_expr(node.children[0])
        if symbol is None:
            self.error(f"Variable '{node.value}' no declarada", node)
            return ERROR
        if symbol.category == 'funcion':
            self.error(f"'{node.value}' es una función y no una variable", node)
            return ERROR
        if not assignable(symbol.type, value_type):
            self.error(f"No se puede asignar '{value_type}' a '{symbol.type}' en '{node.value}'", node)
            return ERROR
        return symbol.type

    def visit_OpBinaria(self, node: ASTNode):#evaluan operadores  y aplican las reglas de tipo,solo emiten error si el resultado es error
        left = self.visit_expr(node.children[0])
        right = self.visit_expr(node.children[1])
        result = binary_result(node.value, left, right)
        if result == ERROR and ERROR not in (left, right):
            self.error(f"Operación '{node.value}' no válida entre '{left}' y '{right}'", node)
        return result

    def visit_OpUnaria(self, node: ASTNode):#evitan operadores aplicando las reglas
        typ = self.visit_expr(node.children[0])
        if typ == ERROR:
            return ERROR
        if typ in NUMERIC:
            return typ
        self.error(f"Operador unario '{node.value}' no válido para '{typ}'", node)
        return ERROR

    def visit_Llamada(self, node: ASTNode):
        """Llamada (value = nombre de la función) -> [argumentos...]"""
        symbol = self.table.lookup(node.value)
        arg_types = [self.visit_expr(arg) for arg in node.children]
        if symbol is None:
            self.error(f"Función '{node.value}' no declarada", node)
            return ERROR
        if symbol.category != 'funcion':
            self.error(f"'{node.value}' no es una función", node)
            return ERROR
        if not symbol.variadic:
            if len(arg_types) != len(symbol.params):
                self.error(f"La función '{node.value}' espera {len(symbol.params)} argumento(s) "
                           f"y recibió {len(arg_types)}", node)
            for i, (actual, expected) in enumerate(zip(arg_types, symbol.params), 1):
                if not assignable(expected, actual):
                    self.error(f"Argumento {i} de '{node.value}': se esperaba '{expected}' "
                               f"y se encontró '{actual}'", node.children[i - 1])
        return symbol.type          # una llamada void solo es válida como sentencia (ver visit_expr)


def format_table(table: SymbolTable) -> str: # costruye la tabla ASCII,alineada con columna , nombre,categoria,tipo,etc
    headers = ("Nombre", "Categoría", "Tipo", "Ámbito", "Línea")
    rows = [(s.name, s.category, s.type_label(), s.scope, str(s.line)) for s in table.all_symbols]
    widths = [max([len(h)] + [len(r[i]) for r in rows]) for i, h in enumerate(headers)]
    widths = [max(w, 6) for w in widths]
    fmt = lambda r: " | ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    sep = "-+-".join("-" * w for w in widths)
    return "\n".join([fmt(headers), sep] + [fmt(r) for r in rows])
