'''
Hardware Lab device driver exercise 4.

Moves a pixel around the display on a micro:bit.
'''

import microbit, utime
import HW_driver
import machine
'''
Standalone test of device driver.
'''
machine.mem32[0x50000518] = 0xFFFFFFFF
machine.mem32[0x50000818] = 0x000000F0
machine.mem32[HW_driver.OUT_SETC4_address] = 0x00000020

while True:
    for n in range(25):
        x = int(n/5)+1
        y = n % 5+1
        HW_driver.display_pixel(x, y)
        utime.sleep_us(500)
   


   