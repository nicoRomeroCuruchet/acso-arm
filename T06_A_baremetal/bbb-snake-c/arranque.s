@ Arranque: lo unico del snake que queda en assembly.
@
@ Son las tres cosas que C no puede hacer por si mismo, porque el codigo
@ que genera el compilador ya las da por hechas:
@   1. que haya un stack (toda funcion de C empieza con un push)
@   2. que las variables globales sin valor inicial valgan 0
@   3. que alguien llame a main
@
@ Este archivo sirve igual para la BeagleBone y para QEMU: no toca ningun
@ periferico. Las direcciones (__stack, __bss_inicio, __bss_fin) las pone
@ el linker script de cada maquina.
@
@ Las cuatro directivas de abajo no generan codigo: son ordenes para el
@ ensamblador.
@
@ +----------------+--------------------------------------+--------------------------------------+
@ | Linea          | Por que esta                         | Si la sacas                          |
@ +----------------+--------------------------------------+--------------------------------------+
@ | .syntax        | Elige la sintaxis moderna, la que    | El ensamblador usa la sintaxis       |
@ | unified        | usan los manuales y la misma para    | vieja, donde algunas instrucciones   |
@ |                | ARM y Thumb                          | se escriben distinto                 |
@ +----------------+--------------------------------------+--------------------------------------+
@ | .arm           | Pide instrucciones ARM de 32 bits.   | Nada, porque es el valor por         |
@ |                | La ROM te entrega el procesador en   | defecto. Esta para que quede dicho   |
@ |                | ese estado, asi que el codigo tiene  |                                      |
@ |                | que estar en ese formato             |                                      |
@ +----------------+--------------------------------------+--------------------------------------+
@ | .global        | Hace visible _start fuera del        | El linker avisa que no encuentra     |
@ | _start         | archivo. El linker script dice       | el simbolo de entrada                |
@ |                | ENTRY(_start) y necesita encontrarlo |                                      |
@ +----------------+--------------------------------------+--------------------------------------+
@ | .section       | Pone este codigo en una seccion con  | El codigo iria a .text mezclado con  |
@ | .inicio, "ax"  | nombre propio, para que el linker    | el de C, y lo primero en memoria     |
@ |                | script pueda ubicarla primera con    | podria ser cualquier funcion         |
@ |                | *(.inicio). La a es "ocupa memoria"  |                                      |
@ |                | y la x es "ejecutable"               |                                      |
@ +----------------+--------------------------------------+--------------------------------------+

        .syntax unified                 @ sintaxis moderna del ensamblador
        .arm                            @ instrucciones ARM de 32 bits
        .global _start                  @ simbolo de entrada visible para el linker

        .section .inicio, "ax"          @ seccion que el linker pone primera
_start:
        cpsid   if                      @ enmascara interrupciones: no las usamos
        ldr     sp, =__stack            @ 1. stack: C lo necesita desde la primera funcion

        ldr     r0, =__bss_inicio       @ 2. r0 = donde empiezan las variables sin inicializar
        ldr     r1, =__bss_fin          @    r1 = donde terminan
        mov     r2, #0                  @    valor a escribir
1:      cmp     r0, r1                  @    ¿llegamos al final?
        strlo   r2, [r0], #4            @    no: pone un 0 (4 bytes) y avanza el puntero
        blo     1b                      @    y repite

        bl      main                    @ 3. salta a C. De aca en mas, todo es snake.c

2:      b       2b                      @ main no deberia volver; si vuelve, se queda aca

        .ltorg                          @ constantes de los "ldr =" de arriba
