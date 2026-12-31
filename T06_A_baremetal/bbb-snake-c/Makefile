AS      = arm-none-eabi-as
CC      = arm-none-eabi-gcc
LD      = arm-none-eabi-ld
OBJCOPY = arm-none-eabi-objcopy
OBJDUMP = arm-none-eabi-objdump
NM      = arm-none-eabi-nm

ASFLAGS = -march=armv7-a -g --warn
# -ffreestanding: no hay sistema operativo ni libc debajo (putc y puts son los nuestros)
# -marm: generar instrucciones ARM y no Thumb, igual que el arranque
CFLAGS  = -march=armv7-a -marm -ffreestanding -O1 -g -Wall -Wextra

# Lo comun a las dos maquinas: el arranque en assembly y el juego en C
COMUN   = arranque.o snake.o

# Para la placa: el archivo tiene que llamarse exactamente MLO
MLO: $(COMUN) plataforma-bbb.o mlo.ld
	$(LD) -T mlo.ld -Map snake-bbb.map $(COMUN) plataforma-bbb.o -o snake-bbb.elf
	$(OBJCOPY) -O binary snake-bbb.elf $@

# Para QEMU: mismo arranque y mismo juego, con el hardware de la placa emulada
snake-qemu.elf: $(COMUN) plataforma-qemu.o qemu.ld
	$(LD) -T qemu.ld -Map snake-qemu.map $(COMUN) plataforma-qemu.o -o $@

%.o: %.s Makefile
	$(AS) $(ASFLAGS) $< -o $@

%.o: %.c plataforma.h Makefile
	$(CC) $(CFLAGS) -c $< -o $@

# Jugar en QEMU. Para salir: Ctrl-A y despues X
qemu: snake-qemu.elf
	qemu-system-arm -M vexpress-a9 -nographic -kernel snake-qemu.elf

# Encabezado del MLO, secciones y donde quedo cada simbolo
dump: MLO
	xxd MLO | head -3
	$(OBJDUMP) -h snake-bbb.elf
	$(NM) -n snake-bbb.elf

# El assembly que genero el compilador para el juego
asm: snake.o
	$(OBJDUMP) -d snake.o

clean:
	rm -f arranque.o snake.o plataforma-bbb.o plataforma-qemu.o \
	      snake-bbb.elf snake-bbb.map MLO snake-qemu.elf snake-qemu.map
