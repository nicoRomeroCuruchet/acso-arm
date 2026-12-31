/* Lo unico que el juego necesita de la maquina: 5 funciones y una constante.
 * Hay dos implementaciones: plataforma-bbb.c y plataforma-qemu.c.
 * El Makefile elige cual se linkea; snake.c es el mismo para las dos. */

#ifndef PLATAFORMA_H
#define PLATAFORMA_H

void plataforma_init(void);             /* prepara UART, timer y LEDs */
void putc(int c);                       /* escribe un caracter; espera si la UART esta ocupada */
int  getc(void);                        /* caracter recibido, o 0 si no llego ninguno */
unsigned int reloj(void);               /* contador que siempre crece */
void leds(unsigned int n);              /* muestra los 4 bits bajos de n en los LEDs */

extern const unsigned int TICK;         /* cuanto avanza reloj() en un paso del juego (0,12 s) */

/* Acceso a un registro de 32 bits de un periferico.
 * "volatile" le avisa al compilador que ese lugar de memoria es hardware:
 * cada lectura y cada escritura del codigo tiene que hacerse de verdad,
 * en el orden escrito, sin optimizarlas. Es el ldr/str del assembly. */
#define REG(direccion)  (*(volatile unsigned int *)(direccion))

#endif
