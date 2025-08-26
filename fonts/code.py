# This example implements a simple two line scroller using
# Adafruit_CircuitPython_Display_Text.
import sys
sys.path.append("/lib")
from rtc import RTC
import os
import board
import busio
import displayio
import framebufferio
import rgbmatrix
import time
import helper
import digitalio
from adafruit_bitmap_font import bitmap_font
from adafruit_matrixportal.network import Network
from adafruit_esp32spi import adafruit_esp32spi
from adafruit_display_text.label import Label

SSID = os.getenv("CIRCUITPY_WIFI_SSID")
PASSWORD = os.getenv("CIRCUITPY_WIFI_PASSWORD")

def DesUpdate():
    TEXT_URL = "http://10.10.10.54/screen/door_screen.php"  # URL to results page

    print("Fetching text from", TEXT_URL)
    # r = requests.get(TEXT_URL)
    r = network.fetch_data(TEXT_URL)

    print("Text recovered: ", r)

    lines = (r).split("<br>")

    # Initialize variables
    text_info = None
    color_info = None
    speed_info = None
    fontOption = None
    button_up= None
    button_down = None
    button_extra = None

    # Loop through each line and extract the values
    for line in lines:
        parts = line.split(":")  # Split each line by ':' to separate key and value
        if len(parts) == 2:
            key = parts[0].strip()
            value = parts[1].strip()
            if key == "Text":
                text_info = value
            elif key == "Hexadecimal":
                result_string = value[1:]
                hex_number = int(result_string, 16)
                color_info = hex_number
                print("Color HEX: ", color_info)
            elif key == "Float":
                speed_info = float(value)  # Convert the value to a float
            elif key == "Option":
                fontOption = value
            elif key == "Button up":
                button_up = int(value)
            elif key == "Button down":
                button_down = int(value)
            elif key == "Button extra":
                button_extra = int(value)
                
    # Print the extracted values
    print("Text:", text_info)
    print("Hexadecimal:", color_info)
    print("Float:", speed_info)
    print("Font:", fontOption)
    print("Button Up:", button_up)
    print("Button down:", button_down)
    print("Button extra:", button_extra)
    
    return [text_info, color_info, speed_info, fontOption, button_up, button_down, button_extra]
# This function will move the hand forward and backwards
def handSlide(forward):
    display.root_group =doorbell
    if bg_hand.x == 16:
        forward = False
    if bg_hand.x == 1:
        forward = True
    if forward:
        bg_hand.x += 1
    else:
        bg_hand.x -= 1
    time.sleep(0.05)
    return forward

# This function will scoot one label a pixel to the left and send it back to
# the far right if it's gone all the way off screen.
def scroll(line, delay):
    # time.sleep(delay)
    # line.x = line.x - 1
    # line_width = line.bounding_box[2]
    # if line.x < -line_width:
    #     line.x = display.width
    line_width = line.bounding_box[2]
    while line.x > -line_width:
        line.x = line.x - 1
        time.sleep(delay)
    line.x = display.width

# If there was a display before (protomatter, LCD, or E-paper), release it so
# we can create ours
displayio.release_displays()

# RGB Matrix setup
matrix = rgbmatrix.RGBMatrix(
    width=32,
    height=16,
    bit_depth=4,
    rgb_pins=[
        board.MTX_R1,
        board.MTX_G1,
        board.MTX_B1,
        board.MTX_R2,
        board.MTX_G2,
        board.MTX_B2,
    ],
    addr_pins=[
        board.MTX_ADDRA,
        board.MTX_ADDRB,
        board.MTX_ADDRC,
        # Add board.MTX_ADDRD if needed
    ],
    clock_pin=board.MTX_CLK,
    latch_pin=board.MTX_LAT,
    output_enable_pin=board.MTX_OE,
)

cwd = ("/" + __file__).rsplit("/", 1)[0]  # Get current working directory

# Load fonts
tiny_font = cwd + "/fonts/spleen-5x8.bdf"
small_font = cwd + "/fonts/spleen-6x12.bdf"
tamzen_font = cwd + "/fonts/TamzenForPowerline5x9r.bdf"
verdana_font = cwd + "/fonts/verdana-6pt.bdf"
NotoSansMediumStrip_font = cwd + "/fonts/NotoSans-Medium-strip-10px.bdf"
Verdana_font = cwd + "/fonts/verdana-7pt.bdf"
RobotoMono_font = cwd + "/fonts/RobotoMono-Bold-7pt.bdf"
Tahoma_font = cwd + "/fonts/tahoma-7pt.bdf"
l_10646_font = cwd + "/fonts/l_10646-7pt.bdf"
ter_font = cwd + "/fonts/ter-u12n.bdf"
ie9_font = cwd + "/fonts/ie9.bdf"
font_ie9 = bitmap_font.load_font(ie9_font)
fontVerdana = bitmap_font.load_font(Verdana_font)
fontRobotoMono = bitmap_font.load_font(RobotoMono_font)
fontTahoma = bitmap_font.load_font(Tahoma_font)
font_l_10646 = bitmap_font.load_font(l_10646_font)
font_ter = bitmap_font.load_font(ter_font)
font_NotoSansMediumStrip = bitmap_font.load_font(NotoSansMediumStrip_font)
font_verdana = bitmap_font.load_font(verdana_font)
fontTiny = bitmap_font.load_font(tiny_font)
fontSmall = bitmap_font.load_font(small_font)
fontTamzen = bitmap_font.load_font(tamzen_font)  # Load the Tamzen font

# Associate the RGB matrix with a display
display = framebufferio.FramebufferDisplay(matrix)

# While preaparing the environment displays an image in the display
splash = displayio.Group()
background = displayio.OnDiskBitmap("RGB_TRI.bmp")
bg_sprite = displayio.TileGrid(background, pixel_shader=background.pixel_shader)

splash.append(bg_sprite)
display.root_group = splash

# Setup Wi-Fi
esp32_cs = digitalio.DigitalInOut(board.ESP_CS)
esp32_ready = digitalio.DigitalInOut(board.ESP_BUSY)
esp32_reset = digitalio.DigitalInOut(board.ESP_RESET)

spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
esp = adafruit_esp32spi.ESP_SPIcontrol(spi, esp32_cs, esp32_ready, esp32_reset)

if esp.status == adafruit_esp32spi.WL_IDLE_STATUS:
    print("ESP32 found and in idle mode")
print("Firmware vers.", esp.firmware_version)
print("MAC addr:", [hex(i) for i in esp.MAC_address])

# Connect to Wi-Fi
for ap in esp.scan_networks():
    print("\t%-23s RSSI: %d" % (ap.ssid, ap.rssi))
print("Connecting to AP...")
while not esp.is_connected:
    try:
        esp.connect_AP(SSID, PASSWORD)
    except OSError as e:
        print("could not connect to AP, retrying: ", e)
        continue

network = Network(status_neopixel=board.NEOPIXEL, esp=esp)

text_info, color_info, speed_info, font_option, button_up, button_down, button_extra = DesUpdate()

# Determine font choice and adjust text position
font_choice = None
if font_option == "verdana":
    font_choice = fontVerdana
    text_y = 2
elif font_option == "ie9":
    font_choice = font_ie9
    text_y = 3
elif font_option == "roboto_mono":
    font_choice = fontRobotoMono
    text_y = 2
elif font_option == "tahoma":
    font_choice = fontTahoma
    text_y = 3
elif font_option == "xl_10646":
    font_choice = font_l_10646
    text_y = 2
elif font_option == "ter":
    font_choice = font_ter
    text_y = 3
elif font_option == "noto_sans_medium_strip":
    font_choice = font_NotoSansMediumStrip
    text_y = 3
else:
    font_choice = fontVerdana
    text_y = 2
    
if "\n" in text_info:
    modified_string = text_info.replace("\n", "   ")
else:
    modified_string = text_info

Date = Label(font_NotoSansMediumStrip, color=0xFF0000)
Date.x = 0
Date.y = 3

Time = Label(fontSmall, color=0x0080FF)
Time.x = 1
Time.y = 12

Time_copy = Label(fontSmall, color=0x0080FF)
Time_copy.x = 1
Time_copy.y = 12
open_close = Label(fontTiny, color=0x00FF00)

Description = Label(fontVerdana)
Description.x = 1
Description.y = 3
# Description.text = "MILL - Makers In Little Lisbon"
Description.text = modified_string
Description.color = color_info

# Create groups with each frame: [DATE + TIME] / [OPEN/CLOSE + DESCRIPTION] / [HANDBELL] / [X_SIGN]
date_time = displayio.Group()
date_time.append(Date)
date_time.append(Time)

state_description = displayio.Group()
state_description.append(Time_copy)
state_description.append(Description)
#state_description.append(open_close)

Time_copy2 = Label(fontSmall, color=0x0080FF)
Time_copy2.x = 1
Time_copy2.y = 12
open_close_copy = Label(fontTiny, color=0x00FF00)


always_open = displayio.Group()
always_open.append(open_close_copy)
always_open.append(Time_copy2)

doorbell = displayio.Group()
handPointer = displayio.OnDiskBitmap("handPointer.bmp")
bg_hand = displayio.TileGrid(handPointer, pixel_shader=handPointer.pixel_shader)
bg_hand.x = 7
doorbell.append(bg_hand)

x_sign = displayio.Group()
Xpointer = displayio.OnDiskBitmap("X_bmp.bmp")
bg_X = displayio.TileGrid(Xpointer, pixel_shader=Xpointer.pixel_shader)
x_sign.append(bg_X)

# Variables for the flow of the environment
## Opendays (Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday)
openDays = [1, 1, 1, 1, 1, 0, 0]

# Initialize a variable to keep track of the last time the action was performed
last_action_time = None
stateAction_time = None

# Define the interval in seconds
interval = 8
intervalState = 30
localtime_refresh = None

# Possible actions groups to display
actions = ["date_time", "state_description", "doorbell"]
number_actions = len(actions)

index = 0
state = actions[index]

open_close_sign = None

override_CloseOpen = False

forward = True

bt_up= button_up
bt_down= button_down
bt_state = button_extra
print("Button_up:", bt_up)
print("Button_down:", bt_down)
# Initialize the button as a digital input with a pull-up resistor
button_up = digitalio.DigitalInOut(board.BUTTON_UP)
button_up.direction = digitalio.Direction.INPUT
button_up.pull = digitalio.Pull.UP

# Initialize the button as a digital input with a pull-up resistor
button_down = digitalio.DigitalInOut(board.BUTTON_DOWN)
button_down.direction = digitalio.Direction.INPUT
button_down.pull = digitalio.Pull.UP

delay = 0.05
# Initialize states
button_state = button_extra # 0 = Normal Mode, 1 = Override Mode (button_extra = 1 means override)
open_close_copy_sign = True  # True = Open, False = Closed
override_count = 0  # Track number of presses
last_button_pressed = None  # Remember last button press (Up or Down)
open_close_copy.text = "OPEN"
open_close_copy.color = 0x00FF00
open_close_copy.x = 6
open_close_copy.y = 4
        
while True:
    # only query the online time once per hour (and on first run)
    if (not localtime_refresh) or (time.monotonic() - localtime_refresh) > 3600:
        try:
            print("Getting time from internet!")
            network.get_local_time()
            localtime_refresh = time.monotonic()
        except RuntimeError as e:
            print("Some error occured, retrying! -", e)
            continue

    # Check if the specified interval has passed and the define the action group to be displayed
    if (not last_action_time) or (time.monotonic() - last_action_time >= interval):
        index += 1

        if index == number_actions:
            index = 0

        state = actions[index]

        # Update the last action time
        last_action_time = time.monotonic()

    # Check if the specified interval has passed and verifies the state of the MILL
    if (not stateAction_time) or (time.monotonic() - stateAction_time >= intervalState):
        if (
            (openDays[time.localtime().tm_wday] == 1)
            and (time.localtime().tm_hour >= 10)
            and (time.localtime().tm_hour < 19)
            and not override_CloseOpen
        ):
            print("Normal")
            # OPENDAY
            open_close.text = "OPEN"
            open_close.color = 0x00FF00
            open_close.x = 6
            open_close.y = 4
            open_close_sign = True
        
        else:
            # # CLOSEDAY
            open_close.text = "CLOSED"
            open_close.color = 0xFF0000
            open_close.x = 2
            open_close.y = 4
            open_close_sign = False
            
        # Update the last action time variable
        stateAction_time = time.monotonic()
    # Update open_close_copy based on day/time if button_extra is 1
    if bt_state == 1:  # Only update if button_extra (bt_state) is 1
        if (
            (openDays[time.localtime().tm_wday] == 1)
            and (time.localtime().tm_hour >= 10)
            and (time.localtime().tm_hour < 19)
            and not override_CloseOpen
        ):
            # If the current time is within open hours
            open_close_copy.text = "OPEN"
            open_close_copy.color = 0x00FF00
            open_close_copy.x = 6
            open_close_copy.y = 4
            open_close_copy_sign = True  # Mark as open
            open_close_sign = True
            
        else:
            # If outside open hours
            open_close_copy.text = "CLOSED"
            open_close_copy.color = 0xFF0000
            open_close_copy.x = 2
            open_close_copy.y = 4
            open_close_copy_sign = False  # Mark as closed
            open_close_sign = False
            
            

        


    if not button_down.value or bt_down==1:
        print("Button Down")
        print("Override")
        bt_up=0
        bt_down=0
        display.root_group = splash
        time.sleep(1)

        bt_state = not bt_state  # Toggle button state

        if last_button_pressed == "down":
            override_count += 1  # If Down was pressed before, increase count
        else:
            override_count = 1  # Reset count if it's a different button
            last_button_pressed = "down"

        if override_count >= 2:  # If Down is pressed twice, reset to Normal Mode
            button_state = 0
            open_close_copy_sign = True
            override_count = 0  # Reset counter
            last_button_pressed = None
        else:
            open_close_copy_sign = False  # Override mode

        open_close_copy.text = "CLOSED"
        open_close_copy.color = 0xFF0000
        open_close_copy.x = 2
        open_close_copy.y = 4

    if not button_up.value or bt_up==1:
        print("Button Up")
        print("Override")
        bt_up=0
        bt_down=0
        display.root_group = splash
        time.sleep(1)

        bt_state = not bt_state  # Toggle button state

        if last_button_pressed == "up":
            override_count += 1  # If Up was pressed before, increase count
        else:
            override_count = 1  # Reset count if it's a different button
            last_button_pressed = "up"

        if override_count >= 2:  # If Up is pressed twice, reset to Normal Mode
            button_state = 0
            open_close_copy_sign = True
            override_count = 0  # Reset counter
            last_button_pressed = None
        else:
            open_close_copy_sign = True  # Override mode

        open_close_copy.text = "OPEN"
        open_close_copy.color = 0x00FF00
        open_close_copy.x = 6
        open_close_copy.y = 4
            
    # Display group [DATE + TIME]
    if state == actions[0]:
        Date.text = helper.date(RTC().datetime)
        Time.text = helper.hh_mm(RTC().datetime)

        display.root_group = date_time
        time.sleep(1)

    # Display group [OPEN/CLOSE + DESCRIPTION]
    if state == actions[1]:
        if bt_state == 1 :
            Time_copy2.text = helper.hh_mm(RTC().datetime)
            display.root_group = always_open 
        else:
            Time_copy.text = helper.hh_mm(RTC().datetime)
            display.root_group = state_description
        scroll(Description, delay)
    # Display group [HAND_POINTER][X_SIGN]
    if state == actions[2]:
        if open_close_sign:
            forward = handSlide(forward)
        elif not open_close_sign or open_close_copy_sign == False:
            x_sign.x = 8
            display.root_group = x_sign

    # Refresh the screen
    display.refresh(minimum_frames_per_second=0)



