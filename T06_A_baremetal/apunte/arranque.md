# Arranque bare metal en ARMv7: de la tarjeta SD a `main`

Apunte de la unidad T06_A. Explica qué pasa en una BeagleBone Black desde que
se enciende hasta que corre la primera línea de un programa en C, y lo compara
paso por paso con el arranque de una PC x86 que se ve en `T06_Modo_Protegido`.

El programa de ejemplo es el snake de la carpeta `bbb-snake-c/`: un juego en C
con 10 instrucciones de assembly. Los números de este apunte (tamaños y
direcciones) son los de esa compilación; cambian cada vez que se modifica el
programa y se pueden volver a obtener con `make dump`.

**Borrador.** Al final hay una lista de lo que falta verificar.

## Contenido

1. [El panorama: PC contra BeagleBone](#1-el-panorama-pc-contra-beaglebone)
2. [El procesador al salir de reset](#2-el-procesador-al-salir-de-reset)
3. [La ROM del chip: el «BIOS» de la placa](#3-la-rom-del-chip-el-bios-de-la-placa)
4. [El archivo MLO](#4-el-archivo-mlo)
5. [Del código fuente al MLO](#5-del-código-fuente-al-mlo)
6. [El linker script](#6-el-linker-script)
7. [El mapa de memoria](#7-el-mapa-de-memoria)
8. [El código de arranque](#8-el-código-de-arranque)
9. [La secuencia completa](#9-la-secuencia-completa)
10. [Lo mismo en QEMU](#10-lo-mismo-en-qemu)
11. [Tabla de paralelos x86 ↔ ARMv7](#11-tabla-de-paralelos-x86--armv7)
12. [Para probar](#12-para-probar)
13. [Dónde leer más](#13-dónde-leer-más)
14. [Pendiente de verificar](#14-pendiente-de-verificar)

---

## 1. El panorama: PC contra BeagleBone

En las dos máquinas el arranque es una cadena de programas: cada uno prepara
un poco más el hardware, carga al siguiente y le pasa el control.

![Cadena de arranque en la PC y en la BeagleBone](figuras/fig1-pc-vs-bbb.svg)

Los eslabones se corresponden uno a uno. Lo que cambia es dónde está cada
programa y cuánto hace:

| Eslabón | PC (x86) | BeagleBone Black (ARMv7) |
|---|---|---|
| Firmware de fábrica | BIOS, en una ROM de la placa madre | ROM dentro del propio chip (AM335x) |
| Primer programa nuestro | Sector de arranque: 512 bytes | Archivo `MLO`: hasta 109 KB |
| Cómo lo encuentra | Primer sector del disco, con firma `55 AA` | Archivo con ese nombre en una partición FAT |
| Dónde lo carga | `0x7C00` | `0x402F0400` (RAM interna del chip) |
| Cargador | GRUB | U-Boot |

En un sistema con Linux, el `MLO` es un cargador chico cuyo único trabajo es
configurar la memoria principal (la DDR de 512 MB) y cargar el U-Boot
completo. En este apunte usamos ese lugar para otra cosa: ponemos
directamente nuestro programa. Entra de sobra.

Una diferencia con los ejemplos de x86 de la materia: en `tp1` y `tp2`
escribimos la ROM, o sea que hacemos el papel del BIOS. En la BeagleBone la
ROM ya viene grabada y no se puede cambiar, así que escribimos el eslabón
siguiente. (Los ejemplos `tp1-vectores` a `tp3-memory-c` de ARM sí arrancan
desde ROM, sobre una placa emulada en QEMU.)

## 2. El procesador al salir de reset

Acá está la diferencia más grande entre las dos arquitecturas. El x86
arranca comportándose como un 8086 de 1978 y hay que llevarlo, paso por paso,
al modo en que se lo va a usar. El ARM arranca directamente en ese modo.

| | x86 | ARMv7-A |
|---|---|---|
| Tamaño de palabra al arrancar | 16 bits (modo real) | 32 bits |
| Primera instrucción | `0xFFFFFFF0` (base oculta de CS + IP) | Vector de reset: `0x00000000` |
| Memoria direccionable | 1 MB, hasta pasar a modo protegido | 4 GB desde el inicio |
| Segmentación | Sí: CS, DS, SS, ES | No existe: direcciones planas |
| Nivel de privilegio | El máximo (anillo 0) | Modo supervisor (SVC), privilegiado |
| Interrupciones | Deshabilitadas | IRQ y FIQ enmascaradas |
| Paginación | Apagada | MMU apagada |

Todo lo que en x86 hace falta para salir del modo real no tiene equivalente
en ARM: no hay línea A20, no hay que armar una GDT, no hay que prender el bit
PE de `CR0` ni hacer el salto lejano para recargar CS.

Lo que sí hay en común es la idea de fondo: el procesador empieza a ejecutar
en una dirección fija, y el diseñador del hardware tiene que haber puesto
memoria no volátil ahí. En la PC es la ROM del BIOS; en la BeagleBone es la
ROM interna del chip.

## 3. La ROM del chip: el «BIOS» de la placa

El AM335x trae un programa grabado de fábrica que no se puede modificar. Es
lo primero que se ejecuta, y hace lo siguiente (manual de TI, capítulo 26):

1. Arma su propio stack y su tabla de vectores de excepción.
2. Enciende un **watchdog** con un plazo de 3 minutos.
3. Configura los relojes: el procesador queda a 500 MHz y la UART recibe 48 MHz.
4. Lee los pines `SYSBOOT` para saber en qué orden probar los dispositivos.
5. Para la tarjeta SD: busca una partición FAT y, adentro, un archivo llamado `MLO`.
6. Lee el encabezado del archivo, copia el programa a la RAM interna y salta.

El watchdog es una red de seguridad. Es un contador independiente del
programa que, si llega a su límite, reinicia la placa. Si el arranque se
cuelga en cualquier punto, a los 3 minutos la placa vuelve a intentar sola.
La contracara es que nuestro programa tiene que apagarlo (o reiniciarle la
cuenta periódicamente); si no, se reinicia en la mitad del juego.

La RAM donde copia el programa es la interna del chip, de 128 KB. No puede
usar la DDR de 512 MB porque todavía no funciona: configurar su controlador
depende de qué memoria tenga cada placa, y eso la ROM no lo sabe.

### Paralelo con el ejemplo `tp2b-ls`

En el ejemplo de x86 de la materia, `mibios.asm` hace en miniatura lo mismo
que esta ROM:

```nasm
init:
        DRAM_Enable                 ; habilita la memoria
        mov     sp,0x3000           ; arma un stack
        ...
        mov     di,0x7c00           ; destino: RAM
        mov     si,init_bootstrap   ; origen: ROM
        mov     cx,init_size
        call    memcopy             ; copia el programa
        jmp     0x0:0x7C00          ; y salta
```

Prepara lo mínimo, copia un programa de la ROM a la RAM y salta. La ROM del
AM335x hace eso mismo, con dos diferencias: el programa lo lee de una tarjeta
SD en lugar de tenerlo adentro, y la dirección de destino no es fija sino que
viene escrita en el propio archivo.

## 4. El archivo MLO

El nombre viene de *MMC Loader* (MMC es la familia de tarjetas a la que
pertenece la SD). La ROM busca exactamente ese nombre, en mayúsculas y sin
extensión.

Por dentro tiene dos partes: un encabezado de 8 bytes y el programa.

![Formato del archivo MLO](figuras/fig3-formato-mlo.svg)

| Bytes | Contenido | En el snake |
|---|---|---|
| 0 a 3 | Tamaño del programa | `0x0000075C` (1884 bytes) |
| 4 a 7 | Dirección donde cargarlo | `0x402F0400` |
| 8 en adelante | El programa, en código de máquina | Empieza con `cpsid if` |

La ROM copia el programa a la dirección indicada y salta a esa misma
dirección. No hay un campo aparte que diga "empezar a ejecutar acá": siempre
se empieza por el primer byte. De ahí sale una regla que condiciona todo lo
que sigue: **la primera instrucción del programa tiene que estar al
principio de la imagen.**

Dos diferencias con el sector de arranque de la PC:

- **No hay firma.** El BIOS exige que el sector termine en `55 AA`. Acá lo
  que identifica al programa es el nombre del archivo; el contenido no se
  valida. Si el encabezado está mal, la ROM copia lo que diga y salta igual.
- **El tamaño no está fijo en 512 bytes.** Lo dice el encabezado, con un
  máximo de 109 KB, que es lo que entra en la zona de la RAM interna
  reservada para la imagen.

Es un binario crudo, sin nombres de símbolos ni secciones. Los bytes van en
*little-endian*, igual que en x86: el menos significativo primero.

## 5. Del código fuente al MLO

![Cadena de compilación](figuras/fig2-del-codigo-al-mlo.svg)

Son tres pasos, y cada uno pierde información que al siguiente no le hace
falta:

| Paso | Herramienta | Qué produce |
|---|---|---|
| Compilar y ensamblar | `gcc -ffreestanding`, `as` | Un `.o` por fuente, con secciones y símbolos sin dirección definitiva |
| Enlazar | `ld -T mlo.ld` | Un ELF: todo junto, con direcciones definitivas |
| Extraer | `objcopy -O binary` | Solo los bytes que van a memoria |

La opción `-ffreestanding` le avisa al compilador que no hay sistema
operativo ni biblioteca estándar debajo. En x86 la cadena es la misma con
otras herramientas: `nasm` para ensamblar y el mismo `ld` para enlazar.

## 6. El linker script

El archivo `mlo.ld` es el plano de la memoria: dice qué va en cada dirección.
Es el mismo lenguaje que los `.ls` de los ejemplos de x86, porque el linker
es el mismo programa.

```
MEMORY
{
        SRAM (rwx) : ORIGIN = 0x402F0400 - 8, LENGTH = 0x1B400
}

SECTIONS
{
        .encabezado :
        {
                LONG(__imagen_fin - __imagen_inicio)    /* tamaño */
                LONG(__imagen_inicio)                   /* dirección de carga */
        } > SRAM

        .text :
        {
                __imagen_inicio = .;
                *(.inicio)              /* arranque.s: tiene que quedar primero */
                *(.text*)               /* el código de C */
                *(.rodata*)             /* constantes y cadenas */
                *(.data*)               /* globales con valor inicial */
                . = ALIGN(4);
                __imagen_fin = .;
        } > SRAM

        .bss (NOLOAD) :
        {
                __bss_inicio = .;
                *(.bss*)
                *(COMMON)
                . = ALIGN(4);
                __bss_fin = .;
        } > SRAM

        __stack = ORIGIN(SRAM) + LENGTH(SRAM);
}
```

Resuelve cuatro problemas:

**El encabezado.** Lo fabrica el propio linker con dos `LONG()`, que escriben
un número de 32 bits en la salida. El tamaño sale de restar dos símbolos, así
que nunca queda desactualizado. El origen de la región está 8 bytes antes de
la dirección de carga para que, después del encabezado, el programa caiga
justo en `0x402F0400`.

**El orden.** La ROM salta al primer byte, así que ahí tiene que estar la
primera instrucción. Para garantizarlo, el código de arranque se pone en una
sección con nombre propio (`.inicio`) y el script la ubica antes que todo lo
demás. Sin eso, el orden dependería de cómo estén listados los archivos en el
`Makefile`.

Hay que distinguir dos niveles. `.inicio`, `.text` y `.rodata` a la izquierda
de los paréntesis son secciones de **entrada**, las que trae cada `.o`. El
`.text` que abre el bloque es una sección de **salida**, la que queda en el
programa final. O sea que el código de arranque termina dentro de `.text`
como todo el resto; el nombre `.inicio` solo sirve para poder ordenarlo.

**Las variables sin valor inicial.** Van a `.bss`, marcada `NOLOAD`: el
linker les reserva direcciones pero no pone nada en el archivo. Guardar 1500
bytes de ceros en la tarjeta SD no tendría sentido.

**Los símbolos para el arranque.** `__stack`, `__bss_inicio` y `__bss_fin` no
existen en ningún archivo fuente: los define el script. El código de arranque
los usa sin conocer sus valores, y por eso el mismo `arranque.s` sirve para
la placa y para QEMU.

## 7. El mapa de memoria

Así queda la RAM interna con el programa cargado:

![Mapa de la RAM interna](figuras/fig4-mapa-de-memoria.svg)

| Zona | Desde | Contenido | ¿Está en el MLO? |
|---|---|---|---|
| Imagen | `0x402F0400` | Código, cadenas y constantes | Sí |
| `.bss` | `0x402F0B5C` | Variables globales sin valor inicial | No |
| Libre | `0x402F1178` | Unos 105 KB sin usar | No |
| Pila | hasta `0x4030B7F8` | Crece hacia abajo desde el tope | No |

El programa y sus datos crecen desde abajo; la pila crece desde arriba. Es la
disposición clásica, la misma que usa un proceso en cualquier sistema
operativo.

Por encima de nuestra zona queda memoria que usó la ROM. Una parte es
interesante para más adelante: la ROM deja ahí una segunda tabla de vectores
en RAM, pensada para que el programa cargado pueda enganchar sus propias
rutinas de atención sin modificar la ROM.

## 8. El código de arranque

`arranque.s` es lo único del programa que está en assembly. Son 10
instrucciones, y hacen las tres cosas que C no puede hacer por sí mismo
porque el código que genera el compilador ya las da por hechas.

```asm
        .section .inicio, "ax"          @ sección que el linker pone primera
_start:
        cpsid   if                      @ enmascara interrupciones
        ldr     sp, =__stack            @ 1. stack

        ldr     r0, =__bss_inicio       @ 2. variables sin inicializar en cero
        ldr     r1, =__bss_fin
        mov     r2, #0
1:      cmp     r0, r1
        strlo   r2, [r0], #4
        blo     1b

        bl      main                    @ 3. salta a C

2:      b       2b                      @ si main vuelve, se queda acá
```

| Línea | Por qué está | Si se saca |
|---|---|---|
| `cpsid if` | No hay rutinas de atención propias. Se fija el estado en lugar de suponerlo | Una interrupción saltaría a un vector que no preparamos |
| `ldr sp, =__stack` | Toda función de C empieza guardando registros en la pila | El primer `push` escribe en una dirección cualquiera |
| Lazo de `.bss` | C garantiza que las globales sin valor inicial valen 0, y esa memoria arranca con basura | Las variables globales empiezan con valores al azar |
| `bl main` | Es `bl` y no `b` para que quede guardado el retorno | — |
| `b 2b` | No hay sistema operativo al que volver | Si `main` retorna, el procesador ejecuta lo que siga en memoria |

### La pila

La pila de ARM es *full descending*: crece hacia direcciones más bajas, y el
`sp` apunta al último dato guardado. Un `push` primero resta y después
escribe. Es el mismo comportamiento que el `push` de x86.

La diferencia está en la llamada a subrutina. En x86, `call` guarda la
dirección de retorno en la pila. En ARM, `bl` la deja en un registro, `lr`, y
no toca la memoria. Por eso una rutina que no llama a nadie puede funcionar
sin pila, y una que sí llama a otra tiene que guardar su `lr` antes:

```asm
puts:
        push    {r4, lr}        @ guarda el retorno, porque va a hacer bl
        ...
        pop     {r4, pc}        @ lo recupera directo en el pc: eso es el ret
```

### El lazo de `.bss`

`strlo` y `blo` son un `str` y un `b` con una condición: solo se ejecutan si
la comparación anterior dio "menor". En ARM casi cualquier instrucción puede
llevar una condición, y eso ahorra saltos. El mismo lazo en x86 necesita dos:

```nasm
ciclo:  cmp     eax, ebx
        jae     fin
        mov     dword [eax], 0
        add     eax, 4
        jmp     ciclo
fin:
```

### Qué más haría un arranque completo

Este es prácticamente el mínimo. Funciona así de corto porque la ROM ya dejó
el programa copiado en una RAM que anda. Según el caso, hay que agregar:

| Situación | Qué se agrega |
|---|---|
| El programa vive en ROM | Copiar `.data` de la ROM a la RAM (ver `tp3-memory-c`) |
| Se usan interrupciones | Tabla de vectores, `VBAR` y una pila para cada modo |
| La RAM principal no funciona | Configurar relojes y el controlador de DDR |

Un programa común sobre Linux también tiene código de arranque: el archivo
`crt1.o`, que el linker agrega solo. Ahí el stack y los ceros de `.bss` los
prepara el kernel. En bare metal no hay nadie debajo, y ese código lo
escribimos nosotros.

## 9. La secuencia completa

![Secuencia de arranque](figuras/fig5-secuencia-de-arranque.svg)

Los tres colores marcan quién ejecuta: la ROM de fábrica, nuestro assembly y
nuestro C. Las dos líneas rojas son los cambios de mano.

Hay 7 pasos antes de que corra una sola instrucción nuestra, y después 4
pasos en assembly (10 instrucciones) antes de llegar a C. A partir de `main`, lo primero
que hace el programa es terminar de preparar el hardware que la ROM no
dejó listo: apagar el watchdog, darle reloj a los periféricos que va a usar,
configurar los pines y la UART.

## 10. Lo mismo en QEMU

QEMU no emula la BeagleBone, así que para probar sin la placa se usa otra
máquina, la `vexpress-a9`. El arranque y el juego no cambian; solo cambian el
linker script y las rutinas de hardware.

| | BeagleBone Black | QEMU `vexpress-a9` |
|---|---|---|
| Quién carga el programa | La ROM del chip, desde la SD | QEMU, con `-kernel snake-qemu.elf` |
| Formato | `MLO`: encabezado + binario | ELF |
| Dirección de carga | `0x402F0400` | `0x60010000` |
| Cómo sabe dónde saltar | Primer byte de la imagen | Campo de entrada del ELF: `ENTRY(_start)` |
| `arranque.s` y `snake.c` | Los mismos | Los mismos |

Esto es posible porque el código de arranque no tiene ninguna dirección
escrita: todas vienen de símbolos que define el linker script de cada
máquina.

## 11. Tabla de paralelos x86 ↔ ARMv7

| Concepto | x86 | ARMv7 / BeagleBone |
|---|---|---|
| Firmware | BIOS en ROM | ROM dentro del chip |
| Primer programa propio | Sector de arranque, 512 bytes, firma `55 AA` | Archivo `MLO`, hasta 109 KB, sin firma |
| Dirección de reset | `0xFFFFFFF0` | Vector de reset |
| Modo inicial | Real, 16 bits | Supervisor, 32 bits |
| Pasaje a 32 bits | GDT, `CR0.PE`, salto lejano | No hace falta |
| Segmentación | CS, DS, SS | No existe |
| Registro de control | `CR0` | `SCTLR` (coprocesador CP15) |
| Tabla de paginación | `CR3` | `TTBR0` |
| Tabla de excepciones | IDT: 256 descriptores (datos) | Tabla de 8 vectores (instrucciones) |
| Ubicar esa tabla | `LIDT` | `VBAR` |
| Deshabilitar interrupciones | `cli` | `cpsid i` |
| Detener hasta una interrupción | `hlt` | `wfi` |
| Llamada a subrutina | `call` apila el retorno | `bl` lo deja en `lr` |
| Retorno | `ret` | `bx lr` o `pop {pc}` |
| Acceso a periféricos | `in` / `out` a puertos | Registros mapeados en memoria |
| Linker script | `mibios.ls` | `mlo.ld`: mismo lenguaje |

## 12. Para probar

Todo se corre desde `bbb-snake-c/`, anteponiendo `../../entorno/run`.

1. **Ver el encabezado.** `make dump` muestra los primeros bytes del `MLO` y
   la dirección de cada símbolo. Verificar que el tamaño del encabezado es el
   tamaño del archivo menos 8.
2. **Romper el orden.** En `arranque.s`, cambiar `.section .inicio, "ax"` por
   `.text`, y en el `Makefile` poner `snake.o` antes que `arranque.o`. Con
   `make dump`, ver qué función quedó en `0x402F0400`. ¿Qué pasaría en la
   placa?
3. **Sacar los ceros.** Comentar el lazo de `.bss` y agregar al principio de
   `main` una línea que imprima `puntos`. En QEMU puede salir 0 igual: ¿por
   qué eso no prueba que el lazo sobra?
4. **Seguir el arranque con el depurador.** Avanzar de a una instrucción
   desde `_start` y mirar cómo cambian `sp` y `r0`.
5. **Ver el arranque de un programa común.** Compilar un "hola mundo" en
   Linux y buscar `_start` con `objdump -d`. ¿Quién llama a `main`?

## 13. Dónde leer más

Los manuales se descargan con los enlaces de [`manuales/`](../../manuales/). Las páginas son las del PDF.

| Documento | Sección | Página | Tema |
|---|---|---|---|
| Cortex-A Programmer's Guide | 14.1 Booting a bare-metal system | 176 | El arranque, explicado con código |
| | 4. Processor Modes and Registers | 47 | Modos y registros |
| | 12. Exception Handling | 154 | Tabla de vectores |
| Manual del AM335x (SPRUH73) | 26.1.4.2 Public RAM Memory Map | 5024 | Mapa de la RAM interna |
| | 26.1.5 Start-up and Configuration | 5025 | Qué hace la ROM |
| | 26.1.8.5 MMC / SD Cards | 5055 | Búsqueda del `MLO` |
| | 26.1.10.2 Image Format for GP Device | 5076 | El encabezado |
| Manual de arquitectura ARMv7 | B1.9.1 Reset | 1204 | Estado después del reset |
| | B1.8.1 Exception vectors | 1164 | Vectores y `VBAR` |

## 14. Pendiente de verificar

- **El programa no fue probado en una placa real.** Corre en QEMU; la versión
  para la BeagleBone compila y el `MLO` tiene el formato correcto, pero no se
  ejecutó en el hardware.
- **El efecto exacto del botón S2.** El apunte dice que hace que la ROM
  pruebe la tarjeta SD antes que la eMMC. El orden completo de dispositivos
  está en el manual de la BeagleBone Black (*System Reference Manual*).
- **Los números cambian con el programa.** Tamaños y direcciones son los de
  la compilación actual. Si se modifica `snake.c`, hay que actualizar las
  constantes al principio de `figuras/generar.py` y volver a correrlo.

---

Las figuras están en `figuras/`, cada una en dos formatos: `.svg` (la imagen
que usa este apunte) y `.excalidraw` (para abrir y editar en Excalidraw).
`figuras/generar.py` las vuelve a generar todas.
