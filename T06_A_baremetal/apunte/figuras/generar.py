#!/usr/bin/env python3
"""Genera las figuras del apunte de arranque.

Por cada figura escribe dos archivos en esta carpeta:
  figN-nombre.excalidraw   para abrir y editar en Excalidraw
  figN-nombre.svg          la imagen que incluye el apunte

Uso:  python3 generar.py

Los numeros de abajo salen de la compilacion de bbb-snake-c. Si el programa
cambia, se actualizan con  ../../entorno/run make dump  y se vuelve a correr.
"""
import json, math, os, random

# ---- datos del programa compilado (make dump en bbb-snake-c) ----
CARGA      = 0x402F0400      # donde lo carga la ROM = _start
TAM        = 0x75C           # tamaño del programa, sin el encabezado
MAIN       = 0x402F0598
BSS_INI    = 0x402F0B5C      # = fin de la imagen
BSS_FIN    = 0x402F1178
STACK      = 0x4030B7F8
ENC_BYTES  = "5C 07 00 00"   # el tamaño, como queda en el archivo (little-endian)

AZUL, VERDE, AMAR, ROSA, VIOL, GRIS, NARA, BLANCO = \
    "#a5d8ff", "#b2f2bb", "#ffec99", "#ffc9c9", "#d0bfff", "#e9ecef", "#ffd8a8", "#ffffff"
NEGRO, ROJO, TENUE = "#1e1e1e", "#c92a2a", "#495057"
CW, LH = 0.6, 1.2            # ancho de caracter y alto de linea, en tamaños de fuente
AQUI = os.path.dirname(os.path.abspath(__file__))
h8 = lambda v: f"0x{v:08X}"


class Figura:
    def __init__(self, nombre):
        self.nombre, self.E, self.n = nombre, [], 0
        random.seed(nombre)

    def _el(self, tipo, x, y, w, h, **k):
        self.n += 1
        d = dict(id=f"{tipo}-{self.n}", type=tipo, x=x, y=y, width=w, height=h, angle=0, strokeColor=NEGRO,
                 backgroundColor="transparent", fillStyle="solid", strokeWidth=1, strokeStyle="solid",
                 roughness=0, opacity=100, groupIds=[], frameId=None, roundness=None,
                 seed=random.randint(1, 2**31), version=1, versionNonce=random.randint(1, 2**31),
                 isDeleted=False, boundElements=None, updated=1, link=None, locked=False)
        d.update(k); self.E.append(d); return d

    def rect(self, x, y, w, h, bg=BLANCO, estilo="solid"):
        return self._el("rectangle", x, y, w, h, backgroundColor=bg, roundness={"type": 3}, strokeStyle=estilo)

    def texto(self, x, y, s, fs=15, color=NEGRO):
        ls = s.split("\n")
        self._el("text", x, y, max(len(l) for l in ls) * fs * CW, len(ls) * fs * LH, strokeColor=color, text=s,
                 originalText=s, fontSize=fs, fontFamily=3, textAlign="left", verticalAlign="top",
                 containerId=None, lineHeight=LH, autoResize=True)

    def linea(self, pts, color=NEGRO, sw=2, estilo="solid", punta=True):
        x0, y0 = pts[0]
        rel = [[px - x0, py - y0] for px, py in pts]
        w = max(p[0] for p in rel) - min(p[0] for p in rel)
        h = max(p[1] for p in rel) - min(p[1] for p in rel)
        self._el("arrow" if punta else "line", x0, y0, w, h, strokeColor=color, strokeWidth=sw, points=rel,
                 lastCommittedPoint=None, startBinding=None, endBinding=None, startArrowhead=None,
                 endArrowhead="arrow" if punta else None, strokeStyle=estilo, **({"elbowed": False} if punta else {}))

    def caja(self, x, y, w, titulo, lineas, bg=BLANCO, ft=18, fs=15, estilo="solid", alto=None):
        for l, f in [(titulo, ft)] + [(l, fs) for l in lineas]:
            assert len(l) * f * CW <= w - 20, f"{self.nombre}: no entra en {w}px: {l!r}"
        h = 10 + ft * LH + (6 + len(lineas) * fs * LH if lineas else 0) + 10
        h = max(h, alto or 0)
        self.rect(x, y, w, h, bg, estilo)
        self.texto(x + 10, y + 10, titulo, ft)
        if lineas:
            self.texto(x + 10, y + 10 + ft * LH + 6, "\n".join(lineas), fs)
        return (x, y, w, h)

    # ---- salida ----
    def guardar(self):
        doc = {"type": "excalidraw", "version": 2, "source": "https://excalidraw.com", "elements": self.E,
               "appState": {"viewBackgroundColor": "#ffffff", "gridSize": None}, "files": {}}
        with open(os.path.join(AQUI, self.nombre + ".excalidraw"), "w") as f:
            json.dump(doc, f, ensure_ascii=False, indent=1)
        xs, ys = [], []
        for e in self.E:
            for px, py in e.get("points", [[0, 0], [e["width"], e["height"]]]):
                xs.append(e["x"] + px); ys.append(e["y"] + py)
        x0, y0, x1, y1 = min(xs) - 20, min(ys) - 20, max(xs) + 20, max(ys) + 20
        esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(" ", "\u00a0")
        raya = lambda e: {"dashed": ' stroke-dasharray="7 5"', "dotted": ' stroke-dasharray="2 4"'}.get(e["strokeStyle"], "")
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.0f} {y0:.0f} {x1-x0:.0f} {y1-y0:.0f}" '
             f'width="{x1-x0:.0f}" height="{y1-y0:.0f}" font-family="DejaVu Sans Mono, Cascadia Code, Consolas, monospace">',
             f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{x1-x0:.0f}" height="{y1-y0:.0f}" fill="white"/>']
        for e in self.E:
            if e["type"] == "rectangle":
                o.append(f'<rect x="{e["x"]:.1f}" y="{e["y"]:.1f}" width="{e["width"]:.1f}" height="{e["height"]:.1f}" rx="8" '
                         f'fill="{e["backgroundColor"]}" stroke="{e["strokeColor"]}"{raya(e)}/>')
            elif e["type"] == "text":
                for i, l in enumerate(e["text"].split("\n")):
                    o.append(f'<text x="{e["x"]:.1f}" y="{e["y"] + (i + 0.8) * e["fontSize"] * LH:.1f}" '
                             f'font-size="{e["fontSize"]}" fill="{e["strokeColor"]}">{esc(l)}</text>')
            else:
                pts = " ".join(f'{e["x"] + p[0]:.1f},{e["y"] + p[1]:.1f}' for p in e["points"])
                o.append(f'<polyline points="{pts}" fill="none" stroke="{e["strokeColor"]}" stroke-width="{e["strokeWidth"]}"{raya(e)}/>')
                if e.get("endArrowhead"):
                    (ax, ay), (bx, by) = e["points"][-2], e["points"][-1]
                    a = math.atan2(by - ay, bx - ax); X, Y = e["x"] + bx, e["y"] + by
                    for s in (0.45, -0.45):
                        o.append(f'<line x1="{X:.1f}" y1="{Y:.1f}" x2="{X - 12 * math.cos(a + s):.1f}" y2="{Y - 12 * math.sin(a + s):.1f}" '
                                 f'stroke="{e["strokeColor"]}" stroke-width="{e["strokeWidth"]}"/>')
        o.append("</svg>")
        with open(os.path.join(AQUI, self.nombre + ".svg"), "w") as f:
            f.write("\n".join(o))
        print(f"{self.nombre}: {len(self.E)} elementos, {x1-x0:.0f} x {y1-y0:.0f}")


# =========================================================================
def fig1():
    """Cadena de arranque: PC contra BeagleBone (en vertical)"""
    F = Figura("fig1-pc-vs-bbb")
    XE, XP, XB, W, ALTO, SEP = 0, 190, 700, 430, 118, 56
    F.texto(XP, -44, "PC (x86)", 24, "#1971c2")
    F.texto(XB, -44, "BeagleBone Black (ARMv7)", 24, "#1971c2")
    filas = [
        ("Reset", NEGRO,
         ("El procesador sale de reset", ["Modo real, 16 bits", "CS:IP = F000:FFF0", "Solo direcciona 1 MB"], GRIS),
         ("El procesador sale de reset", ["Modo supervisor, 32 bits", "PC = vector de reset", "Direcciona 4 GB, sin segmentos"], GRIS)),
        ("Firmware\nde fábrica:\nno se toca", ROJO,
         ("BIOS", ["ROM en la placa madre", "Inicializa el hardware", "Busca un disco de arranque"], ROSA),
         ("ROM del chip", ["Dentro del AM335x", "Configura relojes y watchdog", "Busca MLO en la SD (FAT)"], ROSA)),
        ("Primer\nprograma\nnuestro", "#1971c2",
         ("Sector de arranque", ["512 bytes, con firma 55 AA", "El BIOS lo carga en 0x7C00", "y salta ahí"], AZUL),
         ("Archivo MLO", ["Hasta 109 KB, sin firma", "La ROM lo carga en 0x402F0400", "(RAM interna del chip) y salta ahí"], AZUL)),
        ("Cargador", NEGRO,
         ("GRUB", ["Pasa a modo protegido", "Lee el kernel del disco", "y lo copia a memoria"], GRIS),
         ("U-Boot", ["Configura la DDR de 512 MB", "Lee el kernel de la SD", "y lo copia a memoria"], GRIS)),
        ("Sistema\noperativo", NEGRO,
         ("Kernel", ["Linux u otro sistema"], GRIS),
         ("Kernel", ["Linux u otro sistema"], GRIS)),
    ]
    y = 0
    for i, (etq, col, pc, bbb) in enumerate(filas):
        F.texto(XE, y + 14, etq, 18, col)
        for x, (t, l, c) in ((XP, pc), (XB, bbb)):
            F.caja(x, y, W, t, l, c, ft=20, fs=16, alto=ALTO)
            if i:
                F.linea([(x + W / 2, y - SEP + 4), (x + W / 2, y - 4)])
        F.linea([(XP + W + 8, y + ALTO / 2), (XB - 8, y + ALTO / 2)], "#868e96", 2, "dotted", punta=False)
        y += ALTO + SEP
    F.texto(XP, y - 26, "En este apunte el MLO no es un cargador: es directamente nuestro programa,\n"
                        "y la cadena termina ahí (no hay U-Boot ni kernel).", 15, "#1971c2")
    F.guardar()


def fig2():
    """Del codigo fuente al MLO"""
    F = Figura("fig2-del-codigo-al-mlo")
    W = 560
    pasos = [
        ("Fuentes", ["arranque.s        10 instrucciones en assembly",
                     "snake.c           el juego",
                     "plataforma-bbb.c  UART, timer, LEDs, watchdog"], AZUL, None),
        ("Archivos objeto (.o)", ["Cada uno trae secciones de ENTRADA:",
                                  "  .inicio   el arranque (nombre elegido por nosotros)",
                                  "  .text     código de C",
                                  "  .rodata   cadenas y constantes",
                                  "  .bss      globales sin valor inicial"], GRIS, "as  /  gcc -ffreestanding"),
        ("snake-bbb.elf", ["El linker une todo según mlo.ld:",
                           "  · ubica el programa a partir de " + h8(CARGA),
                           "  · pone .inicio primero, después el código de C",
                           "  · fabrica el encabezado de 8 bytes",
                           "  · reserva .bss sin ponerla en el archivo",
                           "  · define __stack, __bss_inicio, __bss_fin"], AMAR, "ld -T mlo.ld"),
        ("MLO", [f"Solo los bytes, sin nombres ni secciones: {TAM + 8} bytes",
                 f"  8 de encabezado + {TAM} de programa"], VERDE, "objcopy -O binary"),
        ("Tarjeta SD", ["Partición FAT con marca de arranque.",
                        "El archivo se llama exactamente MLO"], NARA, "copiar"),
    ]
    y = 0
    for t, l, c, herramienta in pasos:
        if herramienta:
            F.linea([(W / 2, y - 46), (W / 2, y - 4)])
            F.texto(W / 2 + 14, y - 36, herramienta, 15, "#1971c2")
        b = F.caja(0, y, W, t, l, c)
        y += b[3] + 52
    F.guardar()


def fig3():
    """Formato del archivo MLO y adonde va cada parte"""
    F = Figura("fig3-formato-mlo")
    F.texto(0, -34, "Archivo MLO en la tarjeta SD", 18, "#1971c2")
    a = F.caja(0, 0, 200, "bytes 0 a 3", [ENC_BYTES, "", "tamaño", f"{h8(TAM)}", f"({TAM} bytes)"], AMAR, alto=150)
    b = F.caja(200, 0, 200, "bytes 4 a 7", ["00 04 2F 40", "", "dirección de carga", h8(CARGA)], AMAR, alto=150)
    c = F.caja(400, 0, 420, "byte 8 en adelante", ["C0 00 0C F1  ...", "", "el programa", "empieza con _start: cpsid if",
                                                   f"({TAM} bytes)"], AZUL, alto=150)
    F.linea([(0, 168), (400, 168)], ROJO, 3, punta=False)
    F.texto(0, 178, "Encabezado: la ROM lo lee, lo usa\ny no lo copia a memoria", 14, ROJO)
    F.linea([(400, 168), (820, 168)], "#1971c2", 3, punta=False)
    F.texto(400, 178, "Imagen: es lo que la ROM copia", 14, "#1971c2")
    F.texto(0, 290, "RAM interna del chip", 18, "#1971c2")
    m = F.caja(400, 320, 420, h8(CARGA), ["_start y el resto del programa", "", "La ROM salta acá"], AZUL)
    F.linea([(610, 215), (610, 316)], "#1971c2")
    F.texto(624, 250, "copia", 15, "#1971c2")
    F.linea([(300, 152), (300, 360), (396, 360)], "#868e96", 2, "dashed")
    F.texto(120, 330, "le dice dónde\ncopiar y saltar", 14, TENUE)
    F.texto(0, 440, "ARM es little-endian: el byte menos significativo va primero.\n"
                    f"Por eso {h8(TAM)} aparece en el archivo como {ENC_BYTES}.", 14, TENUE)
    F.guardar()


def fig4():
    """Mapa de la RAM interna"""
    F = Figura("fig4-mapa-de-memoria")
    AX, BX, BW = 0, 130, 520
    filas = [
        ("Vectores en RAM y datos de la ROM", ["Para atender una IRQ sin tabla propia: escribir",
                                               "la dirección del handler en 0x4030CE38"], GRIS, "solid", "0x4030CE00"),
        ("Stack público de la ROM (6 KB)", ["El que usó la ROM. Nosotros no lo usamos"], GRIS, "solid", "0x4030B800"),
        (f"Nuestra pila:  __stack = {h8(STACK)}", ["El sp arranca acá ARRIBA y crece hacia abajo",
                                                   "(full descending): cada push le resta al sp",
                                                   "y después escribe"], AMAR, "solid", ""),
        (f"Libre: unos {(STACK - BSS_FIN) // 1024} KB", ["La pila baja desde arriba; .bss queda abajo", "", ""], BLANCO, "dashed", h8(BSS_FIN)),
        (".bss   (__bss_inicio … __bss_fin)", ["grilla[512]  cuerpo[512]  cabeza  cola  dir",
                                               "dir_pedida  comida  azar  puntos",
                                               "No está en el MLO: arranca con basura y",
                                               "arranque.s la pone en cero"], VIOL, "solid", h8(BSS_INI)),
        (".rodata  y  .data", ["Cadenas, TICK, tablas de movimiento"], VERDE, "solid", ""),
        (".text   código de C", ["puts  dibuja  tecla  espera_tick  paso",
                                 f"main ({h8(MAIN)})  plataforma_init  putc  getc"], AZUL, "solid", ""),
        ("_start   (sección .inicio)", ["Las 10 instrucciones de arranque.s"], AZUL, "solid", h8(CARGA)),
        ("Encabezado: 8 bytes", ["Está en el archivo; la ROM no lo copia"], BLANCO, "dashed", h8(CARGA - 8)),
    ]
    y = 0; pos = {}
    F.texto(AX, -9, "0x40310000", 15, ROJO)
    for t, l, c, e, d in filas:
        b = F.caja(BX, y, BW, t, l, c, estilo=e)
        pos[t] = b; y += b[3]
        if d:
            F.texto(AX, y - 9, d, 15, ROJO)
    r, s = pos[".rodata  y  .data"], pos["_start   (sección .inicio)"]
    lx = BX + BW + 16
    F.linea([(lx, r[1] + 4), (lx, s[1] + s[3] - 4)], "#2f9e44", 4, punta=False)
    F.texto(lx + 12, (r[1] + s[1] + s[3]) / 2 - 36, f"Lo que viaja\nen el MLO:\n{TAM} bytes", 14, "#2f9e44")
    F.linea([(lx + 150, s[1] + s[3] - 20), (BX + BW + 6, s[1] + s[3] - 20)], ROJO)
    F.texto(lx + 12, s[1] + s[3] - 12, "la ROM salta acá", 14, ROJO)
    F.texto(AX, y + 16, "Direcciones altas arriba. Cada número rojo es donde empieza la zona que tiene encima.", 13, ROJO)
    F.guardar()


def fig5():
    """Secuencia de arranque completa"""
    F = Figura("fig5-secuencia-de-arranque")
    XL, WL, XM, WM, XN = 0, 230, 270, 700, 1010
    pasos = [
     ("rom", "1. Encendido (con el botón S2 apretado)",
      ["Se suelta el reset y el procesador empieza a ejecutar",
       "desde el vector de reset. Ahí hay ROM del chip."],
      ["Modo supervisor (SVC), IRQ y FIQ enmascaradas,", "MMU y cachés apagadas."]),
     ("rom", "2. La ROM se prepara a sí misma",
      ["· arma su stack y sus vectores de excepción",
       "· enciende el watchdog: 3 minutos",
       "· configura relojes: procesador 500 MHz, UART 48 MHz"],
      ["Manual de TI (SPRUH73), sección 26.1.5.", "Equivale al BIOS; no se puede cambiar."]),
     ("rom", "3. Arma la lista de dispositivos a probar",
      ["Según los pines SYSBOOT. En la BBB, el botón S2",
       "hace que pruebe la tarjeta SD antes que la eMMC."],
      ["Sin S2 arrancaría el Linux de la eMMC.", "(Sección 26.1.6)"]),
     ("rom", "4. Busca el programa en la tarjeta SD",
      ["Primero prueba sectores fijos (modo crudo); si no",
       "hay nada, busca una partición FAT con marca de",
       "arranque y adentro un archivo llamado MLO."],
      ["La ROM entiende FAT. El BIOS de la PC", "lee un sector fijo. (Sección 26.1.8.5)"]),
     ("rom", "5. Lee el encabezado: los primeros 8 bytes",
      [f"tamaño = {h8(TAM)} ({TAM})     dirección = {h8(CARGA)}"],
      ["Lo fabrica mlo.ld con dos LONG().", "(Sección 26.1.10.2)"]),
     ("rom", "6. Copia el programa a la RAM interna",
      [f"{TAM} bytes a partir de {h8(CARGA)}"],
      ["RAM de 128 KB dentro del chip.", "La DDR todavía no funciona."]),
     ("rom", f"7. Salta a {h8(CARGA)}",
      ["Siempre al primer byte que copió. No sabe qué es",
       "_start: el MLO no tiene nombres de símbolos."],
      ["Entrega: MMU y cachés apagadas, vectores", "en la ROM, watchdog corriendo. (26.1.5.2)"]),
     ("asm", "8. cpsid if",
      ["Enmascara IRQ y FIQ: no hay handlers nuestros."],
      ["Primera instrucción de arranque.s:", "mlo.ld pone .inicio antes que todo."]),
     ("asm", "9. ldr sp, =__stack",
      [f"sp = {h8(STACK)}. Pila full descending: crece hacia",
       "abajo, y el sp apunta al último dato guardado."],
      ["Toda función de C empieza con un push.", "Igual que el push de Intel."]),
     ("asm", "10. Lazo cmp / strlo / blo: pone .bss en cero",
      [f"De {h8(BSS_INI)} a {h8(BSS_FIN)}, de a 4 bytes."],
      [".bss no viaja en el MLO. C promete que", "las globales sin valor inicial valen 0."]),
     ("asm", "11. bl main",
      ["Salta a C. Si main volviera, sigue un lazo infinito."],
      ["Fin del assembly: 10 instrucciones."]),
     ("c", "12. main() llama a plataforma_init()",
      ["Apaga el watchdog, da reloj a GPIO1, UART0 y TIMER2,",
       "configura pines, LEDs, UART a 115200 y el timer."],
      ["Sin apagar el watchdog, la placa se", "reinicia a los 3 minutos."]),
     ("c", "13. El programa",
      ["Cartel de bienvenida por la UART, espera una tecla",
       "y empieza el lazo del juego."],
      ["Primera señal de vida: si se ve el cartel,", "todo lo anterior funcionó."]),
    ]
    COL = {"rom": ROSA, "asm": AZUL, "c": VERDE}
    y, prev, fases = 0, None, {}
    for f, t, l, nts in pasos:
        b = F.caja(XM, y, WM, t, l, COL[f], ft=19, fs=16)
        F.texto(XN, y + 12, "\n".join(nts), 14, TENUE)
        F.linea([(XM + WM + 6, y + b[3] / 2), (XN - 10, y + b[3] / 2)], "#adb5bd", 1, "dotted", punta=False)
        if prev:
            F.linea([(XM + WM / 2, prev[1] + prev[3] + 3), (XM + WM / 2, y - 3)])
        prev = b
        fases.setdefault(f, [y, y]); fases[f][1] = y + b[3]
        y += b[3] + 36
    banda = {"rom": ("ROM del chip", ["Código de fábrica.", "No se puede tocar.", "Hace de «BIOS»."], ROSA),
             "asm": ("arranque.s", ["Assembly nuestro:", "lo que C no puede", "hacer solo."], AZUL),
             "c": ("Código en C", ["snake.c y", "plataforma-bbb.c"], VERDE)}
    for f, (ya, yb) in fases.items():
        t, l, c = banda[f]
        F.rect(XL, ya, WL, yb - ya, c)
        F.texto(XL + 12, ya + 14, t, 20)
        F.texto(XL + 12, ya + 14 + 20 * LH + 8, "\n".join(l), 14)
    for f in ("asm", "c"):
        yy = fases[f][0] - 18
        F.linea([(XL, yy), (XN + 380, yy)], ROJO, 2, "dashed", punta=False)
    F.guardar()


if __name__ == "__main__":
    for f in (fig1, fig2, fig3, fig4, fig5):
        f()
