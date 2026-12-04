# MicroPython, Raspberry Pi Pico. ЧЕРНОВИК: на железе ещё не проверен.
# SCK=GP10, WS=GP11, данные SD пар 1..8 = GP2..GP9.
# Читает блок кадров и отправляет по USB (блоки идут с паузами, этого хватает для карты).
import array
import struct
import sys

import rp2
from machine import Pin

FS = 16000
N = 1024
SKIP = 320  # отсчёты после пуска SCK, пока микрофоны выходят из ожидания (2^14 тактов)
WORDS = (SKIP + N) * 64 // 4  # 64 такта на кадр, 8 бит за такт, 4 такта в слове


# side-set: бит 0 = SCK (GP10), бит 1 = WS (GP11)
@rp2.asm_pio(sideset_init=(rp2.PIO.OUT_LOW, rp2.PIO.OUT_LOW),
             in_shiftdir=rp2.PIO.SHIFT_LEFT, autopush=True, push_thresh=32)
def i2s8():
    wrap_target()
    set(x, 30)          .side(0b00)
    label("left")
    nop()               .side(0b01)   # фронт SCK
    in_(pins, 8)        .side(0b01)
    jmp(x_dec, "left")  .side(0b00)
    nop()               .side(0b01)   # 32-й такт левого слота
    in_(pins, 8)        .side(0b01)
    set(x, 30)          .side(0b10)   # WS = 1 на спаде SCK, правый канал
    label("right")
    nop()               .side(0b11)
    in_(pins, 8)        .side(0b11)
    jmp(x_dec, "right") .side(0b10)
    nop()               .side(0b11)   # 32-й такт правого слота
    in_(pins, 8)        .side(0b11)
    wrap()


@micropython.viper
def unpack(raw, out, n: int):
    r = ptr32(raw)
    o = ptr16(out)
    for s in range(n):
        for slot in range(2):          # 0: L/R=GND, 1: L/R=3V3
            base = s * 16 + slot * 8
            for line in range(8):
                v = 0
                for bit in range(1, 17):   # бит 0 - задержка I2S
                    word = r[base + (bit >> 2)]
                    shift = (3 - (bit & 3)) * 8 + line
                    v = (v << 1) | ((word >> shift) & 1)
                # нечётные MIC (3V3) идут первыми в паре
                o[s * 16 + line * 2 + (1 - slot)] = v


for i in range(2, 10):
    Pin(i, Pin.IN)
sm = rp2.StateMachine(0)
raw = array.array("I", bytes(WORDS * 4))
out = array.array("h", bytes(N * 16 * 2))
dma = rp2.DMA()
ctrl = dma.pack_ctrl(size=2, inc_read=False, inc_write=True, treq_sel=4)  # DREQ PIO0 RX0
count = 0
while True:
    # init каждый раз: программа начинается с начала, FIFO пуст
    sm.init(i2s8, freq=FS * 64 * 3, in_base=Pin(2), sideset_base=Pin(10))
    dma.config(read=sm, write=raw, count=WORDS, ctrl=ctrl, trigger=True)
    sm.active(1)
    while dma.active():
        pass
    sm.active(0)
    if count < 4:  # первый запуск микрофонов: 2^18 тактов
        count += 1
        continue
    unpack(memoryview(raw)[SKIP * 16:], out, N)
    sys.stdout.buffer.write(b"\xaa\x55\xaa\x55" + struct.pack("<I", count))
    sys.stdout.buffer.write(out)
    count += 1
