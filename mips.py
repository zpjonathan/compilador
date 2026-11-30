"""
MÓDULO: mips.py
PROYECTO FINAL: COMPILADORES - FASE 4 (PARTE B)
(Plantilla)

Generador de Código Objeto: traduce los cuádruplos de la Fase 4 a ensamblador
MIPS32 que se ejecuta en el simulador MARS.

Decisiones de diseño (ver el enunciado):
  - Todas las variables y temporales viven en memoria; cada cuádruplo carga sus
    operandos en registros, opera y guarda el resultado (sin asignación de registros).
  - Cada valor ocupa 8 bytes: los int y las direcciones de string usan la
    primera palabra; los float se manejan como double (registros $f).
  - Globales en .data con etiqueta g_<nombre>. Locales, parámetros y
    temporales en el registro de activación, direccionados desde $fp.
"""

from typing import Dict, List, Optional

from intermedio import Quad
#-------------------------------------------------------------------------------------------------
#CONSTANTE AUXILIARES DE LITERALES Y ESTADOS INICIAL DE MIPSGENERATOR
#--------------------------------------------------------------------------------------------------
#runtime_error define los mmensaje de error en tiempo de ejecucion (divsion por cero o desvordamento 
# mas de 1000 llamadas anidadas)
RUNTIME_ERRORS = { 
    '__err_div': "[ERROR DE EJECUCION] Division entre cero",
    '__err_stack': "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas",
}
MAX_DEPTH = 1000 # desbordamiento


def is_literal(op: str) -> bool: # identifica si un operador es literal comienza con "" o digito y deduce su tipo
    # str, int
    return op[0] == '"' or op[0].isdigit()


def literal_type(op: str) -> str:
    if op[0] == '"':
        return 'string'
    return 'float' if '.' in op else 'int'


class MipsGenerator:#separa las variables globales,prepara la lista donde se acumularan la secciones y lleva el registro de cadenas

    def __init__(self, code: List[Quad], types: Dict[str, Dict[str, str]],
                 return_types: Dict[str, str]):
        self.code = code
        self.types = types
        self.return_types = return_types
        self.globals = {n: t for n, t in types[''].items() if not self.is_temp(n)}
        self.data: List[str] = []
        self.text: List[str] = []
        self.strings: Dict[str, str] = {}      # literal -> etiqueta
        self.doubles: Dict[str, str] = {}      # literal -> etiqueta
        self.func = ''                          # función actual ('' = código global)
        self.slots: Dict[str, int] = {}         # nombre -> desplazamiento desde $fp
        self.pending: List[str] = []            # tipos de los 'param' pendientes
        self.counter = 0
#----------------------------------------------------------------------------------------------------------------
#TIPOS,DIRECIONES DE MEMORIA Y CARGA/ALMACENAMIENTO
    @staticmethod
    def is_temp(name: str) -> bool:
        return name[0] == 't' and name[1:].isdigit()

    def emit(self, line: str):
        self.text.append("    " + line)

    def label(self, name: str):
        self.text.append(f"{name}:")

    def unique(self, prefix: str) -> str:
        self.counter += 1
        return f"{prefix}{self.counter}"

    # ---------- tipos y ubicaciones ----------
    #metodo que consulta el tipodel operador del ambito dela funciona actual o en el global
    def type_of(self, op: str) -> str:
        if is_literal(op):
            return literal_type(op)
        return self.types[self.func].get(op) or self.types[''][op]

    def address(self, name: str) -> str:
        """Dirección de memoria de una variable o temporal."""
        if name in self.slots:
            return f"{self.slots[name]}($fp)"
        self.emit(f"la $t9, g_{name}")
        return "0($t9)"

    def string_label(self, literal: str) -> str: # registran literales de cadena y dobles de precicion
        if literal not in self.strings:
            self.strings[literal] = f"str{len(self.strings) + 1}"
            self.data.append(f"{self.strings[literal]}: .asciiz {literal}")
        return self.strings[literal]

    def double_label(self, literal: str) -> str:
        if literal not in self.doubles:
            self.doubles[literal] = f"dbl{len(self.doubles) + 1}"
            self.data += [".align 3", f"{self.doubles[literal]}: .double {literal}"]
        return self.doubles[literal]

    # ---------- carga y almacenamiento ----------
    def load_word(self, op: str, reg: str): #abstraen acceso de memoria y registros,usan instruciones de palabra
        """Carga un int o la dirección de un string en un registro entero."""
        if op[0] == '"':
            self.emit(f"la {reg}, {self.string_label(op)}")
        elif op[0].isdigit():
            self.emit(f"li {reg}, {op}")
        else:
            self.emit(f"lw {reg}, {self.address(op)}")

    def load_double(self, op: str, freg: str):
        if is_literal(op):
            self.emit(f"la $t9, {self.double_label(op)}")
            self.emit(f"l.d {freg}, 0($t9)")
        else:
            self.emit(f"l.d {freg}, {self.address(op)}")

    def store_word(self, reg: str, name: str):
        self.emit(f"sw {reg}, {self.address(name)}")

    def store_double(self, freg: str, name: str):
        self.emit(f"s.d {freg}, {self.address(name)}")

    # ---------- estructura del programa,segmento ,prologo y epilogo ----------
    def generate(self) -> str:#divide los cuadruplos en inicializacion global,funciones y arranque final,analiza todo en un unico archivo
        # Variables globales: 8 bytes cada una, alineadas para los double.
        for name in self.globals:
            self.data += [".align 3", f"g_{name}: .space 8"]
        self.data += [".align 2", "__depth: .word 0"]
        for lbl, msg in RUNTIME_ERRORS.items():
            self.data.append(f"{lbl}_msg: .asciiz \"{msg}\"")

        segments = self.split_segments() #calcual los offset en pila para cada variable
        # Un inicializador global puede llamar a una función; solo el segmento
        # que contiene 'halt' es la secuencia final de arranque (call main + halt).
        global_init = [(n, qs) for n, qs in segments if not n and not any(q.op == 'halt' for q in qs)]
        function_segments = [(n, qs) for n, qs in segments if n]
        program_segments = [(n, qs) for n, qs in segments if not n and any(q.op == 'halt' for q in qs)]
        self.text += [".text", ".globl main", "main:"]
        self.emit("li $t0, -8")
        self.emit("and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)")
        self.emit("move $fp, $sp")
        self.emit("j __entry" if global_init else "j __program_call")

        if global_init:
            self.label("__entry")
            for name, quads in global_init: self.segment(name, quads)
            self.emit("j __program_call")
        for name, quads in function_segments: self.segment(name, quads)
        self.label("__program_call")
        for name, quads in program_segments: self.segment(name, quads)
        self.runtime()
        return "\n".join([".data"] + self.data + [""] + self.text) + "\n"

    def split_segments(self):
        """Separa el código global de cada función."""
        segments, current, name = [], [], ''
        for q in self.code:
            if q.op == 'func':
                segments.append((name, current))
                current, name = [], q.arg1
            current.append(q)
            if q.op == 'end_func':
                segments.append((name, current))
                current, name = [], None
        if current:
            segments.append((name, current))
        return [(n or '', qs) for n, qs in segments if qs]

    def segment(self, name: str, quads: List[Quad]):
        self.func = name
        self.slots = {}
        is_final_startup = (not name and any(q.op == 'halt' for q in quads))
        local_names = [] if is_final_startup else [n for n in self.types[name] if name or self.is_temp(n)]
        params = quads[0].arg2.split(", ") if name and quads[0].arg2 else []
        n = len(params)
        for k, p in enumerate(params):
            self.slots[p] = 16 + 8 * (n - 1 - k)        # los pushea el llamador
        locals_ = [x for x in local_names if x not in self.slots]
        for i, x in enumerate(locals_):
            self.slots[x] = -8 * (i + 1)
        frame_size = 8 * len(locals_)

        for q in quads:
            self.text.append(f"    # {q}")
            if q.op == 'func':
                self.prologue(q.arg1, frame_size)
            elif q.op == 'end_func':
                self.epilogue(name)
            else:
                if not name and frame_size and q is quads[0]:
                    self.emit(f"addi $sp, $sp, -{frame_size}   # temporales del codigo global")
                self.translate(q)
        if not name and not is_final_startup and frame_size:
            self.emit(f'addi $sp, $sp, {frame_size}   # libera temporales de inicialización global')


    def prologue(self, name: str, frame_size: int):#guaerda ,actualiza,reserva espacio para locales/temporales e incremente
        self.label(f"f_{name}")
        self.emit("addi $sp, $sp, -16")
        self.emit("sw $ra, 8($sp)")
        self.emit("sw $fp, 0($sp)")
        self.emit("move $fp, $sp")
        if frame_size:
            self.emit(f"addi $sp, $sp, -{frame_size}")
        self.emit("lw $t0, __depth")
        self.emit("addi $t0, $t0, 1")
        self.emit("sw $t0, __depth")
        self.emit(f"li $t1, {MAX_DEPTH}")
        self.emit("bgt $t0, $t1, __err_stack")

    def epilogue(self, name: str):
        if self.return_types[name] != 'void':
            # Llegar aquí significa que no se ejecutó ningún 'return' con valor.
            msg = f"[ERROR DE EJECUCION] La funcion '{name}' termino sin retornar un valor"
            self.data.append(f"__noret_{name}: .asciiz \"{msg}\"")
            self.emit(f"la $a0, __noret_{name}")
            self.emit("j __error")
        self.label(f"f_{name}_ret")
        self.emit("lw $t0, __depth")
        self.emit("addi $t0, $t0, -1")
        self.emit("sw $t0, __depth")
        self.emit("move $sp, $fp")
        self.emit("lw $fp, 0($sp)")
        self.emit("lw $ra, 8($sp)")
        self.emit("addi $sp, $sp, 16")
        self.emit("jr $ra")

    # ---------- traducción de cada cuádruplo ----------
    # Ya resuelto: copia (=), itof, label, goto, param, call, return y halt.

    def translate(self, q: Quad): #mapea cada operacion de cuadruplo a su secuencia MIPS
        op = q.op
        if op == '=':
            if self.type_of(q.result) == 'float':
                self.load_double(q.arg1, "$f0")
                self.store_double("$f0", q.result)
            else:
                self.load_word(q.arg1, "$t0")
                self.store_word("$t0", q.result)
        elif op in ('+', '-', '*', '/', '<', '>', '<=', '>=', '==', '!='):
            self.binary(q)                      # TODO: completar binary()
        elif op == 'itof':
            self.load_word(q.arg1, "$t0")
            self.emit("mtc1 $t0, $f0")
            self.emit("cvt.d.w $f0, $f0")
            self.store_double("$f0", q.result)
        elif op == 'label':
            self.label(q.result)
        elif op == 'goto':
            self.emit(f"j {q.result}")
        elif op == 'param':
            t = self.type_of(q.arg1)
            self.emit("addi $sp, $sp, -8")
            if t == 'float':
                self.load_double(q.arg1, "$f0")
                self.emit("s.d $f0, 0($sp)")
            else:
                self.load_word(q.arg1, "$t0")
                self.emit("sw $t0, 0($sp)")
            self.pending.append(t)
        elif op == 'call':
            self.call(q)
        elif op == 'return':
            if q.arg1 is not None:
                if self.type_of(q.arg1) == 'float':
                    self.load_double(q.arg1, "$f0")
                else:
                    self.load_word(q.arg1, "$v0")
            self.emit(f"j f_{self.func}_ret")
        elif op == 'halt':
            self.emit("li $v0, 10")
            self.emit("syscall")
        elif op == 'neg':
            if self.type_of(q.result) == 'float':
                self.load_double(q.arg1, "$f0")
                self.emit("neg.d $f0, $f0")
                self.store_double("$f0", q.result)
            else:
                self.load_word(q.arg1, "$t0")
                self.emit("neg $t0, $t0")
                self.store_word("$t0", q.result)
        elif op == 'if_false':
            if self.type_of(q.arg1) == 'float':
                self.load_double(q.arg1, '$f0')
                zero = self.double_label('0.0')
                self.emit(f'la $t9, {zero}')
                self.emit('l.d $f2, 0($t9)')
                self.emit('c.eq.d $f0, $f2')
                self.emit(f'bc1t {q.result}')
            else:
                self.load_word(q.arg1, '$t0')
                self.emit(f'beq $t0, $zero, {q.result}')
        else:
            raise NotImplementedError(f"TODO: traducir '{op}'")

    def binary(self, q: Quad):#resuelve comparaciones y aritmetica de double en registro concatenacion/igualdad de cadena
        """t = a op b  (solo int). Ver la tabla del punto B.4 del enunciado.

        Pasos: cargar a en $t0 y b en $t1 con self.load_word (ya distingue
        constantes de variables), operar y guardar $t0 con self.store_word.
          + - *            ->  add / sub / mul
          /                ->  beq $t1, $zero, __err_div   (división entre cero)
                               div $t0, $t1
                               mflo $t0
          < > <= >= == !=  ->  slt / sgt / sle / sge / seq / sne
        Extra opcional: float (instrucciones .d) y string (__concat, __strequal).
        """
        typ = self.type_of(q.result)
        if q.op in ('<', '>', '<=', '>=', '==', '!=') and (self.type_of(q.arg1) == 'float' or self.type_of(q.arg2) == 'float'):
            self.load_double(q.arg1, "$f0")
            self.load_double(q.arg2, "$f2")
            cmp_inst = {'<':'c.lt.d', '>':'c.lt.d', '<=':'c.le.d', '>=':'c.le.d', '==':'c.eq.d', '!=':'c.eq.d'}[q.op]
            if q.op in ('>', '>='):
                self.emit(f"{cmp_inst} $f2, $f0")
            else:
                self.emit(f"{cmp_inst} $f0, $f2")
            true_lbl=self.unique('cmp_true'); end_lbl=self.unique('cmp_end')
            branch_true = q.op != '!=' 
            self.emit(f"{'bc1t' if branch_true else 'bc1f'} {true_lbl}")
            self.emit("li $t0, 0")
            self.emit(f"j {end_lbl}")
            self.label(true_lbl); self.emit("li $t0, 1")
            self.label(end_lbl); self.store_word("$t0", q.result)
            return
        if typ == 'float' and q.op in ('+', '-', '*', '/'):
            self.load_double(q.arg1, "$f0")
            self.load_double(q.arg2, "$f2")
            inst = {'+':'add.d', '-':'sub.d', '*':'mul.d', '/':'div.d'}[q.op]
            if q.op == '/':
                zero = self.double_label('0.0')
                self.emit(f"la $t9, {zero}")
                self.emit("l.d $f4, 0($t9)")
                self.emit("c.eq.d $f2, $f4")
                self.emit("bc1t __err_div")
            self.emit(f"{inst} $f0, $f0, $f2")
            self.store_double("$f0", q.result)
            return
        if q.op == '+' and typ == 'string':
            self.load_word(q.arg1, "$a0")
            self.load_word(q.arg2, "$a1")
            self.emit("jal __concat")
            self.store_word("$v0", q.result)
            return
        if q.op in ('==', '!=') and self.type_of(q.arg1) == 'string':
            self.load_word(q.arg1, "$a0")
            self.load_word(q.arg2, "$a1")
            self.emit("jal __strequal")
            if q.op == '!=':
                self.emit("xori $v0, $v0, 1")
            self.store_word("$v0", q.result)
            return
        self.load_word(q.arg1, "$t0")
        self.load_word(q.arg2, "$t1")
        ops = {'+':'add','-':'sub','*':'mul','<':'slt','>':'sgt','<=':'sle','>=':'sge','==':'seq','!=':'sne'}
        if q.op == '/':
            self.emit("beq $t1, $zero, __err_div")
            self.emit("div $t0, $t1")
            self.emit("mflo $t0")
        elif q.op in ops:
            self.emit(f"{ops[q.op]} $t0, $t0, $t1")
        else:
            raise ValueError(f"Operador binario desconocido: {q.op}")
        self.store_word("$t0", q.result)

    def call(self, q: Quad): # call,param,return,halt, empilan argumento de 8 bytes ejecutan llamadas
        n = int(q.arg2)
        if n:
            arg_types = self.pending[-n:]
            del self.pending[-n:]
        else:
            arg_types = []
        if q.arg1 == 'imprimir':
            # Los argumentos ya están en la pila: el primero en la dirección más alta.
            for i, t in enumerate(arg_types):
                offset = 8 * (n - 1 - i)
                if i:
                    self.emit("li $a0, 32")
                    self.emit("li $v0, 11                 # espacio")
                    self.emit("syscall")
                if t == 'float':
                    self.emit(f"l.d $f12, {offset}($sp)")
                    self.emit("li $v0, 3                  # print_double")
                elif t == 'string':
                    self.emit(f"lw $a0, {offset}($sp)")
                    self.emit("li $v0, 4                  # print_string")
                else:
                    self.emit(f"lw $a0, {offset}($sp)")
                    self.emit("li $v0, 1                  # print_int")
                self.emit("syscall")
            self.emit("li $a0, 10")
            self.emit("li $v0, 11                 # salto de linea")
            self.emit("syscall")
        else:
            self.emit(f"jal f_{q.arg1}")
        if n:
            self.emit(f"addi $sp, $sp, {8 * n}           # saca los argumentos")
        if q.result:
            if self.type_of(q.result) == 'float':
                self.store_double("$f0", q.result)
            else:
                self.store_word("$v0", q.result)

    # ---------- rutinas de apoyo (runtime) ----------
    def runtime(self):#implementa la aritmetica entera,float y de cadena,reservando memoria dinamica
        self.text.append("""
# ======================= RUNTIME =======================
# __concat: $a0 = s1, $a1 = s2  ->  $v0 = nueva cadena s1 + s2 (memoria con sbrk)
__concat:
    move $t4, $a0
    move $t5, $a1
    li $t6, 0
    move $t0, $t4
__cc_len1:
    lb $t1, 0($t0)
    beqz $t1, __cc_len2s
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len1
__cc_len2s:
    move $t0, $t5
__cc_len2:
    lb $t1, 0($t0)
    beqz $t1, __cc_alloc
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len2
__cc_alloc:
    addi $a0, $t6, 1
    li $v0, 9
    syscall
    move $t7, $v0
    move $t0, $v0
__cc_cp1:
    lb $t1, 0($t4)
    beqz $t1, __cc_cp2
    sb $t1, 0($t0)
    addi $t0, $t0, 1
    addi $t4, $t4, 1
    j __cc_cp1
__cc_cp2:
    lb $t1, 0($t5)
    sb $t1, 0($t0)
    beqz $t1, __cc_done
    addi $t0, $t0, 1
    addi $t5, $t5, 1
    j __cc_cp2
__cc_done:
    move $v0, $t7
    jr $ra

# __strequal: $a0, $a1  ->  $v0 = 1 si son iguales, 0 si no
__strequal:
    lb $t0, 0($a0)
    lb $t1, 0($a1)
    bne $t0, $t1, __se_no
    beqz $t0, __se_yes
    addi $a0, $a0, 1
    addi $a1, $a1, 1
    j __strequal
__se_yes:
    li $v0, 1
    jr $ra
__se_no:
    li $v0, 0
    jr $ra

# Errores de ejecución: imprimen el mensaje y terminan el programa.
__err_div:
    la $a0, __err_div_msg
    j __error
__err_stack:
    la $a0, __err_stack_msg
    j __error
__error:
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall""")
