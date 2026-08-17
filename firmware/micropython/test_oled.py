from machine import Pin, I2C
import ssd1306
import time

i2c = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)
oled = ssd1306.SSD1306_I2C(128, 64, i2c, addr=0x3C)

oled.fill(0)
oled.text("HOLA MUNDO", 20, 28)
oled.show()

print("OLED OK")

while True:
    time.sleep(1)
