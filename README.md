# Micro:bit Embedded Systems Programming

MicroPython programs for the BBC micro:bit covering low-level GPIO register
control and inter-device radio communication.

- `HW_driver.py` – LED display driver written directly against GPIO memory
  registers (no display library), supporting single-pixel and full-display
  control
- `HW_program.py` – uses the driver to animate a pixel moving across the display
- `commlab.py` – radio communication protocol between a hub and satellite
  device, including handshaking, measurement requests, and acknowledgements

Requires a BBC micro:bit and the MicroPython firmware/runtime.
