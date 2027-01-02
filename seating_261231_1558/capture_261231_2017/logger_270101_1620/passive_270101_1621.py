"""One passive 10-second capture via mpremote run on a dedicated Raspberry Pi Pico H."""

import sys, time, gc, binascii
from machine import Pin, mem32
from array import array
import rp2


# Two adjacent positive-logic beam inputs. 1 + 1 + 15*32 + 18 = 500 clocks/sample.
@rp2.asm_pio(in_shiftdir=rp2.PIO.SHIFT_LEFT, autopush=True, push_thresh=16)
def beam_pair():
    wrap_target()
    in_(pins, 2)
    set(x, 14)
    label("pause")
    jmp(x_dec, "pause")[31]
    nop()[17]
    wrap()


# DOUT first, SCK idles low. Exactly 25 pulses select channel A, gain 128.
@rp2.asm_pio(in_shiftdir=rp2.PIO.SHIFT_LEFT, set_init=rp2.PIO.OUT_LOW)
def scale_reader():
    wrap_target()
    wait(0, pin, 0)
    set(x, 23)
    label("bits")
    set(pins, 1)
    in_(pins, 1)
    set(pins, 0)
    jmp(x_dec, "bits")
    set(pins, 1)[1]
    set(pins, 0)
    push()
    wait(1, pin, 0)
    wrap()


N = 2500
MAX_ADC = 1100
FDEBUG = 0x50200008  # PIO0 on RP2040 only


def check_optics(rx, tx):
    # Both off, A only, B only, both on. Bits are HIGH when blocked.
    for on in (0, 1, 2, 3):
        tx[0](on & 1)
        tx[1](on >> 1)
        time.sleep_ms(20)
        for _ in range(12):
            if (rx[0]() | rx[1]() << 1) != (3 ^ on):
                raise RuntimeError(
                    "Optical self-test failed with enable mask " + str(on)
                )
            time.sleep_ms(1)


def checksum(data, seed):
    if hasattr(binascii, "crc32"):
        return binascii.crc32(data, seed) & 0xFFFFFFFF
    value = seed ^ 0xFFFFFFFF
    for byte in data:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xEDB88320 if value & 1 else 0)
    return value ^ 0xFFFFFFFF


def dump(beams, times, adc, clock, n, flags, elapsed):
    crc = 0

    def send(s):
        nonlocal crc
        crc = checksum((s + "\n").encode(), crc)
        print(s)

    send("PICO1,500,8,2500,HIGH,25")
    for i in range(N):
        send("B,%d,%d,%d" % (i, times[i], beams[i]))
    for i in range(n):
        send("W,%d,%d,%d" % (i, clock[i], adc[i]))
    send("STATUS,%d,%d,%d" % (n, flags, elapsed))
    print("CRC,%08x" % crc)


def run():
    if sys.platform != "rp2" or "RP2040" not in sys.implementation._machine:
        raise RuntimeError("RP2040 required")
    tx = [Pin(k, Pin.OUT, value=0) for k in (6, 7)]
    rx = [Pin(k, Pin.IN, Pin.PULL_UP) for k in (4, 5)]
    dout = Pin(2, Pin.IN, Pin.PULL_UP)
    clock = Pin(3, Pin.OUT, value=0)
    opt = None
    adc = None
    try:
        check_optics(rx, tx)
        # Reset the ADC only. Outputs stay disconnected from all moving equipment.
        clock.on()
        time.sleep_ms(1)
        clock.off()
        time.sleep_ms(600)
        if dout():
            raise RuntimeError("Scale did not become ready")
        words = array("H", (0 for _ in range(N)))
        times = array("I", (0 for _ in range(N)))
        readings = array("I", (0 for _ in range(MAX_ADC)))
        stamps = array("I", (0 for _ in range(MAX_ADC)))
        opt = rp2.StateMachine(0, beam_pair, freq=1000000, in_base=rx[0])
        adc = rp2.StateMachine(
            1, scale_reader, freq=1000000, in_base=dout, set_base=clock
        )
        if opt.rx_fifo() or adc.rx_fifo():
            raise RuntimeError("Stale input queue")
        gc.collect()
        mem32[FDEBUG] = 3
        i = n = 0
        print("READY")
        t0 = time.ticks_us()
        opt.active(1)
        adc.active(1)
        while i < N:
            now = time.ticks_diff(time.ticks_us(), t0)
            if now > 10500000:
                raise RuntimeError("Beam acquisition timed out")
            if opt.rx_fifo():
                words[i] = opt.get()
                times[i] = now
                i += 1
            if adc.rx_fifo():
                if n >= MAX_ADC:
                    raise RuntimeError("ADC buffer full")
                readings[n] = adc.get()
                stamps[n] = time.ticks_diff(time.ticks_us(), t0)
                n += 1
        elapsed = time.ticks_diff(time.ticks_us(), t0)
        flags = mem32[FDEBUG] & 3
    finally:
        if opt is not None:
            opt.active(0)
        if adc is not None:
            adc.active(0)
        Pin(3, Pin.OUT, value=0)
        for pin_out in tx:
            pin_out.off()
    dump(words, times, readings, stamps, n, flags, elapsed)


if __name__ == "__main__":
    run()
