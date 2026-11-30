.data
.align 3
g_global: .space 8
.align 3
g_decimal: .space 8
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
.align 3
dbl1: .double 2.5
__noret_sumar: .asciiz "[ERROR DE EJECUCION] La funcion 'sumar' termino sin retornar un valor"
.align 3
dbl2: .double 0.0
.align 3
dbl3: .double 1.25
str1: .asciiz "Compilacion correcta"
__noret_main: .asciiz "[ERROR DE EJECUCION] La funcion 'main' termino sin retornar un valor"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    j __entry
__entry:
    # (=, 4, , global)
    li $t0, 4
    la $t9, g_global
    sw $t0, 0($t9)
    # (=, 2.5, , decimal)
    la $t9, dbl1
    l.d $f0, 0($t9)
    la $t9, g_decimal
    s.d $f0, 0($t9)
    j __program_call
    # (func, sumar, a, b, )
f_sumar:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -8
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # (+, a, b, t1)
    lw $t0, 24($fp)
    lw $t1, 16($fp)
    add $t0, $t0, $t1
    sw $t0, -8($fp)
    # (return, t1, , )
    lw $v0, -8($fp)
    j f_sumar_ret
    # (end_func, sumar, , )
    la $a0, __noret_sumar
    j __error
f_sumar_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # (func, main, , )
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -64
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # (param, global, , )
    addi $sp, $sp, -8
    la $t9, g_global
    lw $t0, 0($t9)
    sw $t0, 0($sp)
    # (param, 3, , )
    addi $sp, $sp, -8
    li $t0, 3
    sw $t0, 0($sp)
    # (call, sumar, 2, t2)
    jal f_sumar
    addi $sp, $sp, 16           # saca los argumentos
    sw $v0, -16($fp)
    # (=, t2, , resultado)
    lw $t0, -16($fp)
    sw $t0, -8($fp)
    # (itof, 2, , t3)
    li $t0, 2
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -32($fp)
    # (/, decimal, t3, t4)
    la $t9, g_decimal
    l.d $f0, 0($t9)
    l.d $f2, -32($fp)
    la $t9, dbl2
    l.d $f4, 0($t9)
    c.eq.d $f2, $f4
    bc1t __err_div
    div.d $f0, $f0, $f2
    s.d $f0, -40($fp)
    # (=, t4, , calculo)
    l.d $f0, -40($fp)
    s.d $f0, -24($fp)
    # (label, , , L1)
L1:
    # (>, resultado, 0, t5)
    lw $t0, -8($fp)
    li $t1, 0
    sgt $t0, $t0, $t1
    sw $t0, -48($fp)
    # (if_false, t5, , L2)
    lw $t0, -48($fp)
    beq $t0, $zero, L2
    # (-, resultado, 1, t6)
    lw $t0, -8($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -56($fp)
    # (=, t6, , resultado)
    lw $t0, -56($fp)
    sw $t0, -8($fp)
    # (goto, , , L1)
    j L1
    # (label, , , L2)
L2:
    # (>=, calculo, 1.25, t7)
    l.d $f0, -24($fp)
    la $t9, dbl3
    l.d $f2, 0($t9)
    c.le.d $f2, $f0
    bc1t cmp_true1
    li $t0, 0
    j cmp_end2
cmp_true1:
    li $t0, 1
cmp_end2:
    sw $t0, -64($fp)
    # (if_false, t7, , L3)
    lw $t0, -64($fp)
    beq $t0, $zero, L3
    # (param, "Compilacion correcta", , )
    addi $sp, $sp, -8
    la $t0, str1
    sw $t0, 0($sp)
    # (param, calculo, , )
    addi $sp, $sp, -8
    l.d $f0, -24($fp)
    s.d $f0, 0($sp)
    # (call, imprimir, 2, )
    lw $a0, 8($sp)
    li $v0, 4                  # print_string
    syscall
    li $a0, 32
    li $v0, 11                 # espacio
    syscall
    l.d $f12, 0($sp)
    li $v0, 3                  # print_double
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 16           # saca los argumentos
    # (label, , , L3)
L3:
    # (return, 0, , )
    li $v0, 0
    j f_main_ret
    # (end_func, main, , )
    la $a0, __noret_main
    j __error
f_main_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
__program_call:
    # (call, main, 0, )
    jal f_main
    # (halt, , , )
    li $v0, 10
    syscall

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
    syscall
