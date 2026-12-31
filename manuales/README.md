# Manuales

Los PDF no están en el repositorio: son documentos de Arm y de Texas
Instruments con copyright, y sus propias licencias prohíben redistribuirlos.
Se descargan gratis de la página de cada fabricante.

Una vez descargados se pueden dejar en esta misma carpeta: el `.gitignore`
está configurado para que los PDF de acá no se suban.

## Cuáles son y de dónde bajarlos

| Manual | Código | Páginas | Descarga |
|---|---|---|---|
| Cortex-A Series Programmer's Guide | DEN0013 | 391 | <https://developer.arm.com/documentation/den0013/latest> |
| ARMv7-A/R Architecture Reference Manual | DDI0406 | 2720 | <https://developer.arm.com/documentation/ddi0406/latest> |
| Cortex-A8 Technical Reference Manual | DDI0344 | 580 | <https://developer.arm.com/documentation/ddi0344/latest> |
| AM335x Technical Reference Manual | SPRUH73 | 5118 | <https://www.ti.com/lit/pdf/spruh73> |

En las páginas de Arm, el PDF se baja con el botón *Download* de arriba a la
derecha.

## Para qué sirve cada uno

| Manual | Qué es | Cuándo abrirlo |
|---|---|---|
| Programmer's Guide | Una guía escrita para ser leída de corrido | Para entender un tema por primera vez. Empezar por acá |
| Architecture Reference Manual | La definición oficial de la arquitectura ARMv7 | Para consultar el detalle exacto de una instrucción, un registro o una excepción |
| Cortex-A8 TRM | Lo particular del procesador que usa la BeagleBone | Rara vez: cachés y registros propios de ese núcleo |
| AM335x TRM | El manual del chip de la BeagleBone: la ROM y todos los periféricos | Para cualquier dirección o registro de UART, timers, GPIO, relojes |

## Qué leer para el arranque

Los números de página son los del PDF.

| Manual | Sección | Página | Tema |
|---|---|---|---|
| Programmer's Guide | 14.1 Booting a bare-metal system | 176 | El arranque, explicado con código |
| | 4. ARM Processor Modes and Registers | 47 | Modos y registros |
| | 12. Exception Handling | 154 | Tabla de vectores |
| | 13. Interrupt Handling | 167 | Interrupciones |
| AM335x TRM | 26.1.4.2 Public RAM Memory Map | 5024 | Mapa de la RAM interna |
| | 26.1.5 Start-up and Configuration | 5025 | Qué hace la ROM al encender |
| | 26.1.8.5 MMC / SD Cards | 5055 | Cómo busca el archivo `MLO` |
| | 26.1.10.2 Image Format for GP Device | 5076 | El encabezado del `MLO` |
| Architecture Reference Manual | B1.3 Processor modes and core registers | 1139 | Modos y registros de cada uno |
| | B1.8.1 Exception vectors | 1164 | Vectores y `VBAR` |
| | B1.9.1 Reset | 1204 | Estado del procesador después del reset |

Las páginas corresponden a estas versiones: DEN0013D, DDI0406C.d y SPRUH73Q.
En otras revisiones pueden correrse.
