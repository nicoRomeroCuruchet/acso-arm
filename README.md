# acso-arm

Material de **Arquitectura del Computador y Sistemas Operativos (ACSO)** sobre
ARMv7.

Por ahora contiene un solo ejemplo: un snake *bare metal* escrito en C, con 10
instrucciones de assembly para el arranque. Se juega desde una terminal serie
y corre en dos máquinas con el mismo código:

- **BeagleBone Black**: se genera un archivo `MLO` que la ROM de la placa
  carga desde la tarjeta SD.
- **QEMU** (máquina `vexpress-a9`): para probar sin la placa.

## Apunte

[**Arranque bare metal en ARMv7: de la tarjeta SD a `main`**](T06_A_baremetal/apunte/arranque.md)
explica qué pasa en la placa desde que se enciende hasta que corre la primera
línea de C, con figuras y los paralelos con el arranque de una PC x86.
Es un borrador.

Los manuales de Arm y de Texas Instruments que se usan están listados en
[`manuales/`](manuales/), con los enlaces de descarga y qué secciones leer.

## Archivos

Todo está en [`T06_A_baremetal/bbb-snake-c/`](T06_A_baremetal/bbb-snake-c/).

| Archivo | Qué es |
|---|---|
| `arranque.s` | Lo único en assembly: pone el stack, limpia `.bss` y llama a `main` |
| `snake.c` | El juego, igual para las dos máquinas |
| `plataforma.h` | Las 5 funciones que el juego necesita del hardware |
| `plataforma-bbb.c` | Esas funciones para la BeagleBone: UART, timer, LEDs, watchdog |
| `plataforma-qemu.c` | Las mismas para la placa emulada |
| `mlo.ld`, `qemu.ld` | Linker scripts: dónde queda cada cosa en memoria |

## Cómo compilar

Hacen falta el compilador cruzado, `make` y QEMU. En Debian o Ubuntu son los
paquetes `gcc-arm-none-eabi`, `binutils-arm-none-eabi`, `make` y
`qemu-system-arm`.

```bash
cd T06_A_baremetal/bbb-snake-c
make qemu       # compila y juega en QEMU (salir: Ctrl-A y después X)
make MLO        # genera el archivo para la BeagleBone Black
make dump       # encabezado del MLO, secciones y dirección de cada símbolo
make asm        # el assembly que generó el compilador
```

Se juega con `w`, `a`, `s` y `d` en minúscula.

## Estado

Corre en QEMU. La versión para la BeagleBone Black compila y genera un `MLO`
con el formato correcto, pero todavía no fue probada en la placa.
