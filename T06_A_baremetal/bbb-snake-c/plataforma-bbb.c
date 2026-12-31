/* Hardware de la BeagleBone Black.
 * Direcciones del manual del AM335x (SPRUH73): cap. 2, 8, 9, 19, 20 y 25. */

#include "plataforma.h"

#define WDT_WWPS                REG(0x44E35034) /* watchdog: escrituras pendientes */
#define WDT_WSPR                REG(0x44E35048) /* watchdog: arranque / parada */
#define CM_PER_TIMER2_CLKCTRL   REG(0x44E00080) /* reloj del timer 2 */
#define CM_PER_GPIO1_CLKCTRL    REG(0x44E000AC) /* reloj del GPIO1 */
#define CM_WKUP_UART0_CLKCTRL   REG(0x44E004B4) /* reloj de la UART0 */
#define CLKSEL_TIMER2_CLK       REG(0x44E00508) /* de donde toma el reloj el timer 2 */
#define CONF_GPMC_A5            REG(0x44E10854) /* pin del LED USR0 */
#define CONF_GPMC_A6            REG(0x44E10858) /* pin del LED USR1 */
#define CONF_GPMC_A7            REG(0x44E1085C) /* pin del LED USR2 */
#define CONF_GPMC_A8            REG(0x44E10860) /* pin del LED USR3 */
#define CONF_UART0_RXD          REG(0x44E10970) /* pin de recepcion de la UART0 */
#define CONF_UART0_TXD          REG(0x44E10974) /* pin de transmision de la UART0 */
#define GPIO1_OE                REG(0x4804C134) /* GPIO1: direccion de cada pin */
#define GPIO1_CLEARDATAOUT      REG(0x4804C190) /* GPIO1: poner pines en 0 */
#define GPIO1_SETDATAOUT        REG(0x4804C194) /* GPIO1: poner pines en 1 */
#define UART_THR                REG(0x44E09000) /* UART0: dato a transmitir */
#define UART_RHR                REG(0x44E09000) /* UART0: dato recibido (misma direccion) */
#define UART_DLL                REG(0x44E09000) /* UART0: divisor, parte baja (idem) */
#define UART_DLH                REG(0x44E09004) /* UART0: divisor, parte alta */
#define UART_LCR                REG(0x44E0900C) /* UART0: formato de la linea */
#define UART_LSR                REG(0x44E09014) /* UART0: estado */
#define UART_MDR1               REG(0x44E09020) /* UART0: modo */
#define TIMER2_TCLR             REG(0x48040038) /* timer 2: control */
#define TIMER2_TCRR             REG(0x4804003C) /* timer 2: contador (cuenta hacia arriba) */
#define TIMER2_TLDR             REG(0x48040040) /* timer 2: valor de recarga */

#define LEDS            0x01E00000              /* bits 21 a 24: USR0 a USR3 */

const unsigned int TICK = 2880000;              /* un paso = 0,12 s; el timer cuenta a 24 MHz */

/* Habilita el reloj de un modulo y espera a que este funcionando */
static void habilita_reloj(volatile unsigned int *clkctrl)
{
        *clkctrl = 2;                           /* 2 = modulo habilitado */
        while (*clkctrl & 0x30000)              /* campo IDLEST: 0 = funcionando */
                ;                               /* espera */
}

void plataforma_init(void)
{
        /* --- apagar el watchdog: si no, reinicia la placa al rato --- */
        WDT_WSPR = 0xAAAA;                      /* primera clave */
        while (WDT_WWPS & 0x10)                 /* ¿todavia procesando la escritura? */
                ;                               /* espera */
        WDT_WSPR = 0x5555;                      /* segunda clave: watchdog detenido */
        while (WDT_WWPS & 0x10)
                ;

        /* --- relojes: los perifericos arrancan sin reloj, o sea apagados --- */
        habilita_reloj(&CM_PER_GPIO1_CLKCTRL);
        habilita_reloj(&CM_WKUP_UART0_CLKCTRL);
        CLKSEL_TIMER2_CLK = 1;                  /* 1 = el cristal de la placa, 24 MHz */
        habilita_reloj(&CM_PER_TIMER2_CLKCTRL);

        /* --- pines: que funcion cumple cada pata del chip --- */
        CONF_GPMC_A5 = 7;                       /* modo 7 = GPIO: LED USR0 */
        CONF_GPMC_A6 = 7;                       /* USR1 */
        CONF_GPMC_A7 = 7;                       /* USR2 */
        CONF_GPMC_A8 = 7;                       /* USR3 */
        CONF_UART0_RXD = 0x30;                  /* modo 0, entrada habilitada, pull-up */
        CONF_UART0_TXD = 0;                     /* modo 0, salida */

        /* --- LEDs como salida --- */
        GPIO1_OE &= ~LEDS;                      /* pone en 0 los 4 bits: 0 = salida */

        /* --- UART a 115200 8N1 --- */
        UART_MDR1 = 7;                          /* deshabilitada mientras se configura */
        UART_LCR  = 0x83;                       /* 8 bits, sin paridad + acceso al divisor */
        UART_DLL  = 26;                         /* divisor = 48 MHz / (16 * 115200) = 26 */
        UART_DLH  = 0;
        UART_LCR  = 0x03;                       /* 8 bits, sin paridad, modo normal */
        UART_MDR1 = 0;                          /* modo UART comun: encendida */

        /* --- timer contando libre --- */
        TIMER2_TCLR = 0;                        /* detenido mientras se configura */
        TIMER2_TLDR = 0;                        /* al desbordar vuelve a 0 */
        TIMER2_TCRR = 0;                        /* arranca de 0 */
        TIMER2_TCLR = 3;                        /* en marcha + recarga automatica */
}

void putc(int c)
{
        while (!(UART_LSR & 0x20))              /* bit 5 en 1 = se puede transmitir */
                ;                               /* espera */
        UART_THR = c;                           /* transmite */
}

int getc(void)
{
        if (!(UART_LSR & 0x01))                 /* bit 0 en 1 = llego un dato */
                return 0;                       /* no llego nada */
        return UART_RHR & 0xFF;                 /* lee el dato y se queda con el byte */
}

unsigned int reloj(void)
{
        return TIMER2_TCRR;                     /* este timer ya cuenta hacia arriba */
}

void leds(unsigned int n)
{
        GPIO1_CLEARDATAOUT = LEDS;              /* apaga los 4 */
        GPIO1_SETDATAOUT = (n & 15) << 21;      /* prende los que estan en 1 */
}
