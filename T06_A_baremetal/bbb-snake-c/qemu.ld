/* Snake en C para QEMU vexpress-a9: todo en RAM, cargado con -kernel. */
ENTRY(_start)

SECTIONS
{
        . = 0x60010000;
        .text :
        {
                *(.inicio)              /* arranque.s: tiene que quedar primero */
                *(.text*)               /* el codigo de C */
                *(.rodata*)             /* constantes y cadenas de C */
                *(.data*)               /* globales con valor inicial */
        }
        .bss :                          /* globales sin valor inicial */
        {
                . = ALIGN(4);
                __bss_inicio = .;       /* arranque.s pone en 0 desde aca... */
                *(.bss*)
                *(COMMON)
                . = ALIGN(4);
                __bss_fin = .;          /* ...hasta aca */
        }
        . = ALIGN(8);
        . += 0x4000;                    /* 16 KB de stack */
        __stack = .;
}
