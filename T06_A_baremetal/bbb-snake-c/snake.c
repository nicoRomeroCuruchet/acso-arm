/* Snake bare metal, version en C. Se juega desde una terminal serie (115200 8N1).
 *
 * Es el mismo juego que bbb-snake/mlo-snake.s, funcion por funcion.
 * Lo que alla eran registros (r4 a r10), aca son variables globales.
 *
 * Pantalla: se dibuja con secuencias de escape ANSI, que cualquier terminal
 * entiende. ESC[fila;columnaH mueve el cursor; ESC[2J borra la pantalla.
 *
 * Como se guarda la vibora:
 *   - Cada casilla del tablero tiene un numero: celda = fila * 32 + columna.
 *   - "cuerpo" es una cola circular con las celdas que ocupa, en orden.
 *     La cabeza avanza por un extremo y la cola se borra por el otro.
 *   - "grilla" tiene un byte por casilla (0 libre, 1 ocupada) para saber
 *     rapido si la cabeza choca contra el cuerpo.
 */

#include "plataforma.h"

#define ANCHO   32                              /* columnas del tablero */
#define ALTO    16                              /* filas del tablero */
#define CELDAS  (ANCHO * ALTO)                  /* 512 casillas */
#define INICIO  ((ALTO / 2) * ANCHO + ANCHO / 2 - 2)    /* celda donde nace la cola */

enum { ARRIBA, DERECHA, ABAJO, IZQUIERDA };     /* 0, 1, 2, 3 */

/* Cambio de columna y de fila para cada direccion */
static const signed char mov_columna[4] = {  0, 1, 0, -1 };
static const signed char mov_fila[4]    = { -1, 0, 1,  0 };

/* Estado del juego. Todas estas van a .bss: no ocupan lugar en el MLO
 * y arrancan en 0 porque arranque.s limpia esa zona antes de llamar a main. */
static unsigned char  grilla[CELDAS];           /* 1 byte por casilla */
static unsigned short cuerpo[CELDAS];           /* cola circular de celdas */
static unsigned int   cabeza;                   /* indice de la cabeza en "cuerpo"   (era r4) */
static unsigned int   cola;                     /* indice de la cola en "cuerpo"     (era r5) */
static unsigned int   dir;                      /* direccion actual                  (era r6) */
static unsigned int   dir_pedida;               /* la que pidio el jugador           (era r7) */
static unsigned int   comida;                   /* celda donde esta la comida        (era r8) */
static unsigned int   azar;                     /* estado del generador de azar      (era r9) */
static unsigned int   puntos;                   /* puntaje                           (era r10) */

/* ------------------------------------------------------------------------ */
/* Rutinas de pantalla                                                      */

/* Escribe una cadena terminada en 0. A diferencia del puts de la libc,
 * no agrega salto de linea. */
static void puts(const char *s)
{
        while (*s)                              /* hasta el 0 del final */
                putc(*s++);                     /* escribe el caracter y avanza */
}

/* Escribe n (0 a 999) en decimal, siempre con 3 digitos */
static void putnum(unsigned int n)
{
        putc('0' + n / 100);                    /* centenas */
        putc('0' + n / 10 % 10);                /* decenas */
        putc('0' + n % 10);                     /* unidades */
}

/* Pone el caracter c en una celda del tablero */
static void dibuja(unsigned int celda, int c)
{
        puts("\033[");                          /* ESC [ */
        putnum(celda / ANCHO + 2);              /* fila; +2 porque la fila 1 es el marco */
        putc(';');
        putnum(celda % ANCHO + 2);              /* columna; +2 porque la columna 1 es el marco */
        putc('H');                              /* H: fin de la orden "mover cursor" */
        putc(c);                                /* el caracter */
}

/* Escribe el puntaje en su lugar de la pantalla */
static void muestra_puntaje(void)
{
        puts("\033[19;10H");                    /* cursor a la fila 19, columna 10 */
        putnum(puntos);
}

/* Escribe +--------...--------+ */
static void linea_marco(void)
{
        putc('+');                              /* esquina */
        for (int i = 0; i < ANCHO; i++)
                putc('-');
        putc('+');                              /* esquina */
        puts("\r\n");
}

/* Borra la pantalla y dibuja el marco vacio */
static void dibuja_tablero(void)
{
        puts("\033[2J\033[H\033[?25l");         /* borrar, cursor arriba, ocultar cursor */
        linea_marco();                          /* borde de arriba */
        for (int fila = 0; fila < ALTO; fila++) {
                putc('|');                      /* borde izquierdo */
                for (int col = 0; col < ANCHO; col++)
                        putc(' ');              /* interior vacio */
                putc('|');                      /* borde derecho */
                puts("\r\n");
        }
        linea_marco();                          /* borde de abajo */
        puts("Puntaje: 000\r\nMover: w a s d (minuscula)\r\n");
}

/* ------------------------------------------------------------------------ */
/* Teclado y tiempo                                                         */

/* Se queda hasta que llegue un caracter */
static void espera_tecla(void)
{
        while (getc() == 0)
                ;
}

/* Si c es una tecla de movimiento, anota la direccion pedida.
 * Solo acepta w a s d en minuscula. Las flechas no: la terminal las manda
 * como tres bytes (ESC [ y una letra mayuscula) y los tres se ignoran. */
static void tecla(int c)
{
        unsigned int nueva;

        switch (c) {
        case 'w': nueva = ARRIBA;    break;
        case 'd': nueva = DERECHA;   break;
        case 's': nueva = ABAJO;     break;
        case 'a': nueva = IZQUIERDA; break;
        default:  return;                       /* cualquier otra tecla se ignora */
        }
        if ((nueva ^ dir) != 2)                 /* las opuestas difieren en 2 (0-2 y 1-3) */
                dir_pedida = nueva;             /* si no es marcha atras, se acepta */
}

/* Deja pasar un paso de tiempo. Mientras tanto lee el teclado, asi el
 * juego responde aunque la vibora todavia no se haya movido. */
static void espera_tick(void)
{
        unsigned int comienzo = reloj();

        while (reloj() - comienzo < TICK) {     /* la resta sin signo sigue bien aunque el contador de la vuelta */
                int c = getc();
                if (c) tecla(c);
        }
}

/* ------------------------------------------------------------------------ */
/* El juego                                                                 */

/* Elige al azar una casilla libre y dibuja la comida */
static void pone_comida(void)
{
        do {
                azar = azar * 1664525 + 1013904223;     /* generador congruencial lineal */
                comida = (azar >> 16) % CELDAS;         /* 9 bits del medio: son mas "azarosos" */
        } while (grilla[comida]);                       /* ocupada: prueba con otro numero */
        dibuja(comida, '*');
}

/* Deja todo listo para empezar una partida */
static void nuevo_juego(void)
{
        for (int i = 0; i < CELDAS; i++)        /* todas las casillas libres */
                grilla[i] = 0;
        dibuja_tablero();

        puntos = 0;
        dir = DERECHA;
        dir_pedida = DERECHA;
        cola = 0;
        for (int i = 0; i < 3; i++) {           /* vibora inicial de 3 casillas */
                cuerpo[i] = INICIO + i;
                grilla[INICIO + i] = 1;
                dibuja(INICIO + i, 'o');
        }
        cabeza = 2;                             /* la cabeza quedo en la posicion 2 */
        dibuja(cuerpo[cabeza], 'O');            /* se redibuja con O mayuscula */

        leds(puntos);
        pone_comida();
}

/* Avanza la vibora una casilla. Devuelve 0 si choco, 1 si sigue viva. */
static int paso(void)
{
        int columna = cuerpo[cabeza] % ANCHO + mov_columna[dir];
        int fila    = cuerpo[cabeza] / ANCHO + mov_fila[dir];
        unsigned int nueva;

        if (columna < 0 || columna >= ANCHO || fila < 0 || fila >= ALTO)
                return 0;                       /* choco contra una pared */
        nueva = fila * ANCHO + columna;

        if (nueva != comida) {                  /* no comio: se saca la punta de la cola */
                grilla[cuerpo[cola]] = 0;
                dibuja(cuerpo[cola], ' ');      /* un espacio borra el dibujo */
                cola = (cola + 1) % CELDAS;     /* despues de 511 vuelve a 0 */
        }                                       /* si comio no se borra: asi crece */

        if (grilla[nueva])
                return 0;                       /* se mordio a si misma */

        dibuja(cuerpo[cabeza], 'o');            /* la cabeza vieja pasa a ser cuerpo */
        cabeza = (cabeza + 1) % CELDAS;
        cuerpo[cabeza] = nueva;
        grilla[nueva] = 1;
        dibuja(nueva, 'O');                     /* la cabeza en su nuevo lugar */

        if (nueva == comida) {
                puntos++;
                leds(puntos);
                muestra_puntaje();
                pone_comida();
        }
        return 1;
}

/* Aca llega arranque.s, con el stack listo y .bss en cero */
int main(void)
{
        plataforma_init();                      /* UART, timer y LEDs */

        puts("\033[2J\033[HSNAKE bare metal (en C)\r\n\r\nApreta una tecla para empezar\r\n");
        espera_tecla();
        azar = reloj();                         /* semilla: depende de cuanto tardo en apretar */

        for (;;) {                              /* una vuelta por partida */
                nuevo_juego();
                do {
                        espera_tick();
                        dir = dir_pedida;       /* la direccion pedida pasa a ser la actual */
                } while (paso());

                puts("\033[21;1HPERDISTE. Apreta una tecla para jugar de nuevo");
                espera_tecla();
        }
}
