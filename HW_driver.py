'''
Hardware Lab device driver exercise.
The code below implements a device driver for the micro:bit LED display.
It provides functions to turn on and off individual pixels and also the entire display
by directly accessing the GPIO registers.
'''
import machine, microbit, utime

'''Register addresses for GPIO in micro:bit'''
#GPIO 0
OUT_address = 0x50000504
OUT_SET_address = 0x50000508
OUT_CLEAR_address = 0x5000050C
#GPIO 1
OUTC4_address = 0x50000804
OUT_SETC4_address = 0x50000808
OUT_CLEARC4_address = 0x5000080C

# Lookup table for each pixel's 32-bit GPIO 0 value
# Input: RC where R is row number and C is column number
# Output: A 32-bit hex value to write to OUT register to turn on that pixel
# Row pin must be set high (1), all other column pins must be set high (1)
# to turn them off except the target column pin which stays low (0)
LookupRC = {
           #Row 1 (R1 = pin 21)
           11: 0xC0200800,  # C1 on, C2/C3/C5 off
           12: 0xD0200000,  # C2 on, C1/C3/C5 off
           13: 0x50200800,  # C3 on, C1/C2/C5 off
           14: 0xD0200800,  # C4 on (GPIO1), C1/C2/C3/C5 off
           15: 0x90200800,  # C5 on, C1/C2/C3 off
           #Row 2 (R2 = pin 22)
           21: 0xC0400800,  # C1 on, C2/C3/C5 off
           22: 0xD0400000,  # C2 on, C1/C3/C5 off
           23: 0x50400800,  # C3 on, C1/C2/C5 off
           24: 0xD0400800,  # C4 on (GPIO1), C1/C2/C3/C5 off
           25: 0x90400800,  # C5 on, C1/C2/C3 off
           #Row 3 (R3 = pin 15)
           31: 0xC0008800,  # C1 on, C2/C3/C5 off
           32: 0xD0008000,  # C2 on, C1/C3/C5 off
           33: 0x50008800,  # C3 on, C1/C2/C5 off
           34: 0xD0008800,  # C4 on (GPIO1), C1/C2/C3/C5 off
           35: 0x90008800,  # C5 on, C1/C2/C3 off
           #Row 4 (R4 = pin 24)
           41: 0xC1000800,  # C1 on, C2/C3/C5 off
           42: 0xD1000000,  # C2 on, C1/C3/C5 off
           43: 0x51000800,  # C3 on, C1/C2/C5 off
           44: 0xD1000800,  # C4 on (GPIO1), C1/C2/C3/C5 off
           45: 0x91000800,  # C5 on, C1/C2/C3 off
           #Row 5 (R5 = pin 19)
           51: 0xC0080800,  # C1 on, C2/C3/C5 off
           52: 0xD0080000,  # C2 on, C1/C3/C5 off
           53: 0x50080800,  # C3 on, C1/C2/C5 off
           54: 0xD0080800,  # C4 on (GPIO1), C1/C2/C3/C5 off
           55: 0x90080800,  # C5 on, C1/C2/C3 off
           }

microbit.display.off()

def clear_display():
    '''
    Turn off all pixels by setting all row pins low and all column pins high.
    Row pins low means no power to LEDs.
    Column pins high means no path to ground for LEDs.
    '''
    # Turn off column 4 on GPIO 1
    machine.mem32[OUTC4_address] = 0x000000F0
    # Set all column pins high (off) and all row pins low (off)
    machine.mem32[OUT_address] = 0xD0000800

def illuminate_display():
    '''
    Turn on all pixels by setting all row pins high and all column pins low.
    Row pins high provides power to LEDs.
    Column pins low completes the circuit to ground.
    '''
    # Turn on column 4 on GPIO 1
    machine.mem32[OUT_CLEARC4_address] = 0x000000F0
    # Set all row pins high (on) and all column pins low (on)
    machine.mem32[OUT_address] = 0x01688000

def display_pixel(row, column):
    '''
    Turn one specific pixel on with all others off.
    Looks up the correct 32-bit value from LookupRC table and writes
    it to the OUT register. Column 4 is handled separately via GPIO 1.
    '''
    # First clear all pixels
    clear_display()
    # Handle column 4 on GPIO 1
    if column == 4:
        # Turn on column 4 by clearing its pin
        machine.mem32[OUT_CLEARC4_address] = 0x000000F0
    else:
        # Make sure column 4 is off
        machine.mem32[OUTC4_address] = 0x000000F0
    # Look up and write the correct value for the target pixel
    machine.mem32[OUT_address] = LookupRC[row * 10 + column]

def main():
    '''
    Standalone test of device driver.
    '''
    machine.mem32[0x50000518] = 0xFFFFFFFF
    machine.mem32[0x50000818] = 0x000000F0
    machine.mem32[OUT_SETC4_address] = 0x00000020
    '''
    Tests display_pixel, illuminate_display and clear_display functions.
    Sequence: clear display, wait 1 second, display centre pixel, wait 1 second
    turn all pixels on, wait 1 second, clear display.
    '''
    # Clear the display
    clear_display()
    utime.sleep(1)

    # Display the centre pixel (row 3, column 3)
    display_pixel(3, 3)
    utime.sleep(1)

    # Turn on all pixels
    illuminate_display()
    utime.sleep(1)

    # Clear the display again
    clear_display()
    

if __name__ == "__main__":
    main()