/* Hardware de la placa que emula QEMU (vexpress-a9). */

#include "plataforma.h"

#define UART_DR   REG(0x10009000)       /* UART PL011: registro de datos */
#define UART_FR   REG(0x10009018)       /* UART PL011: registro de estado (flags) */
#define T_LOAD    REG(0x10011000)       /* timer SP804: valor de recarga */
#define T_VALUE   REG(0x10011004)       /* timer SP804: valor actual (cuenta hacia abajo) */
#define T_CTRL    REG(0x10011008)       /* timer SP804: control */

const unsigned int TICK = 120000;       /* un paso = 0,12 s; el timer cuenta a 1 MHz */

void plataforma_init(void)
{
        T_LOAD = 0xFFFFFFFF;            /* arranca desde el maximo */
        T_CTRL = 0x82;                  /* habilitado, 32 bits, cuenta libre */
}                                       /* la UART de QEMU ya funciona sola */

void putc(int c)
{
        while (UART_FR & 0x20)          /* bit 5 en 1 = buffer de transmision lleno */
                ;                       /* espera */
        UART_DR = c;                    /* transmite */
}

int getc(void)
{
        if (UART_FR & 0x10)             /* bit 4 en 1 = buffer de recepcion vacio */
                return 0;               /* no llego nada */
        return UART_DR & 0xFF;          /* lee el dato y se queda con el byte */
}

unsigned int reloj(void)
{
        return ~T_VALUE;                /* el timer cuenta hacia abajo: se invierte para que crezca */
}

void leds(unsigned int n)
{
        (void)n;                        /* la placa emulada no tiene los LEDs */
}
