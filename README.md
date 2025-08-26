## Project: Window RGB Matrix
This project consists in the use of a programmed RGB Matrix to display information about the time, date and weather status plus a personalizable description at the door.

Thus, in this repository you can find the Adafruit RGB Matrix code (hopefully commented) with the main libraries and bugs.  

## Funcionalities
- Real-time accuracy display of date, time and weather
- Customizable quotes displayed on the lower part
- Code implemented using *CircuitPython* for ATSAMD51J19 microcontroller. 

## Needed hardware
- Adafruit Matrix Portal M4 32x64 with ATSAMD51J19 or similar
- USB-C cable
- Propper power supply (5V)

## Current bugs
- While working without being powered by a serial port from a computer, crashes occasionally.

## Important IP Address for troubleshooting
- http://10.10.10.54/matrix/door_screen.php
- This is the address where they will get the message to be displayed (ignore the contradicting name). If the problem ever comes from an absence of information, check the server and its configurations. 

## Developed by
- Delmont Maria

