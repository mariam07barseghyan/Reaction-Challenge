from machine import Pin, PWM, ADC, I2C
import framebuf
import time
import random


# OLED driver
class SSD1306_I2C(framebuf.FrameBuffer):
    def __init__(self, width, height, i2c, addr=0x3C):
        self.width = width
        self.height = height
        self.i2c = i2c
        self.addr = addr
        self.buffer = bytearray(width * height // 8)
        super().__init__(self.buffer, width, height, framebuf.MONO_VLSB)

        for cmd in (0xAE, 0x20, 0x00, 0x40, 0xA1, 0xA8, height - 1,
                    0xC8, 0xD3, 0x00, 0xDA, 0x12, 0xD5, 0x80,
                    0xD9, 0xF1, 0xDB, 0x30, 0x81, 0xFF, 0xA4,
                    0xA6, 0x8D, 0x14, 0xAF):
            self.command(cmd)
        self.fill(0)
        self.show()

    def command(self, cmd):
        self.i2c.writeto(self.addr, bytes((0x80, cmd)))

    def show(self):
        for cmd in (0x21, 0, self.width - 1, 0x22, 0, self.height // 8 - 1):
            self.command(cmd)
        self.i2c.writeto(self.addr, b"\x40" + self.buffer)


# Components
button = Pin(14, Pin.IN, Pin.PULL_UP)

led = PWM(Pin(15))
led.freq(1000)
led.duty_u16(0)

pot = ADC(28)

i2c = I2C(0, sda=Pin(0), scl=Pin(1))
oled = SSD1306_I2C(128, 64, i2c)

best = None


def show(line1, line2=""):
    oled.fill(0)
    oled.text(line1, 0, 0)
    oled.text(line2, 0, 20)

    # Record line is always visible
    if best is None:
        oled.text("Best: ---", 0, 48)
    else:
        oled.text("Best: %d ms" % best, 0, 48)

    oled.show()


def wait_release():
    while button.value() == 0:
        time.sleep_ms(5)
    time.sleep_ms(30)


def wait_press():
    while True:
        if button.value() == 0:
            time.sleep_ms(25)
            if button.value() == 0:
                wait_release()
                return
        time.sleep_ms(1)


def get_difficulty():
    value = pot.read_u16()
    return 400 + (value * 1100 // 65535)


print("REACTION CHALLENGE")
print("Press the button to start!")
show("REACTION GAME", "Press button")

while True:
    wait_press()

    print("\nGet ready...")
    show("Get ready...")

    delay = random.randint(2000, 5000)
    start_wait = time.ticks_ms()
    false_start = False

    while time.ticks_diff(time.ticks_ms(), start_wait) < delay:
        if button.value() == 0:
            time.sleep_ms(25)
            if button.value() == 0:
                false_start = True
                wait_release()
                break
        time.sleep_ms(1)

    if false_start:
        print("FALSE START! Try again.")
        show("TOO EARLY!", "Press button")
        continue

    limit = get_difficulty()
    print("Time limit:", limit, "ms")
    print("GO! PRESS NOW!")
    show("GO!", "Limit: %d ms" % limit)

    led.duty_u16(65535)
    reaction_start = time.ticks_ms()
    pressed = False

    while time.ticks_diff(time.ticks_ms(), reaction_start) < limit:
        if button.value() == 0:
            press_time = time.ticks_ms()
            time.sleep_ms(25)
            if button.value() == 0:
                reaction_time = time.ticks_diff(press_time, reaction_start)
                pressed = True
                led.duty_u16(0)
                wait_release()
                break
        time.sleep_ms(1)

    led.duty_u16(0)

    if pressed:
        print("Your reaction:", reaction_time, "ms")

        if best is None or reaction_time < best:
            best = reaction_time
            print("NEW RECORD!")
            title = "NEW RECORD!"
        else:
            title = "Good job!"

        show(title, "Time: %d ms" % reaction_time)
    else:
        print("TIME OUT! Too slow.")
        show("TOO SLOW!", "Press button")

    print("Press the button to play again.")
