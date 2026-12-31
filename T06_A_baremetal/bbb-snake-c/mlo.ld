/* Snake en C como MLO para la BeagleBone Black (RAM interna del AM335x). */
ENTRY(_start)

MEMORY
{
        SRAM (rwx) : ORIGIN = 0x402F0400 - 8, LENGTH = 0x1B400
}

SECTIONS
{
        .encabezado :                   /* tamaño y direccion de carga, para la ROM */
        {
                LONG(__imagen_fin - __imagen_inicio)
                LONG(__imagen_inicio)
        } > SRAM

        .text :
        {
                __imagen_inicio = .;
                *(.inicio)              /* arranque.s: tiene que quedar primero */
                *(.text*)               /* el codigo de C */
                *(.rodata*)             /* constantes y cadenas de C */
                *(.data*)               /* globales con valor inicial */
                . = ALIGN(4);
                __imagen_fin = .;
        } > SRAM

        .bss (NOLOAD) :                 /* globales sin valor inicial: no van en el archivo */
        {
                __bss_inicio = .;       /* arranque.s pone en 0 desde aca... */
                *(.bss*)
                *(COMMON)
                . = ALIGN(4);
                __bss_fin = .;          /* ...hasta aca */
        } > SRAM

        __stack = ORIGIN(SRAM) + LENGTH(SRAM);
}
