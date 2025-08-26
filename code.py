# SPDX-FileCopyrightText: 2020 John Park for Adafruit Industries
#
# SPDX-License-Identifier: MIT

# Matrix Weather display
# For Metro M4 Airlift with RGB Matrix shield, 64 x 32 RGB LED Matrix display
# Modified by Delmont Maria
"""
This example queries the Open Weather Maps site API to find out the current
weather for your location... and display it on a screen!
if you can find something that spits out JSON data, we can display it
"""
try:
    import rtc
except ImportError:
    rtc = None
from os import getenv
import time
import board
import gc
import microcontroller
from digitalio import DigitalInOut, Direction, Pull
from adafruit_matrixportal.network import Network
from adafruit_matrixportal.matrix import Matrix
import openweather_graphics  # pylint: disable=wrong-import-position

#in order to avoid the constant crash, it updates the state each given seconds
MIN_UPDATE_INTERVAL = 20

# Get WiFi details, ensure these are setup in settings.toml
ssid = getenv("CIRCUITPY_WIFI_SSID")
password = getenv("CIRCUITPY_WIFI_PASSWORD")
network = Network(status_neopixel=board.NEOPIXEL, debug=True)
def DesUpdate():
    TEXT_URL = "http://10.10.10.54/matrix/door_screen.php"  # URL to results page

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
                
    # Print the extracted values
    print("Text:", text_info)
    print("Hexadecimal:", color_info)
    print("Float:", speed_info)
    print("Font:", fontOption)
    
    gc.collect()
    
    return [text_info, color_info, speed_info, fontOption]

if None in [ssid, password]:
    raise RuntimeError(
        "WiFi settings are kept in settings.toml, "
        "please add them there. The settings file must contain "
        "'CIRCUITPY_WIFI_SSID', 'CIRCUITPY_WIFI_PASSWORD', "
        "at a minimum."
    )

if hasattr(board, "D12"):
    jumper = DigitalInOut(board.D12)
    jumper.direction = Direction.INPUT
    jumper.pull = Pull.UP
    is_metric = jumper.value
elif hasattr(board, "BUTTON_DOWN") and hasattr(board, "BUTTON_UP"):
    button_down = DigitalInOut(board.BUTTON_DOWN)
    button_down.switch_to_input(pull=Pull.UP)

    button_up = DigitalInOut(board.BUTTON_UP)
    button_up.switch_to_input(pull=Pull.UP)
    if not button_down.value:
        print("Down Button Pressed")
        microcontroller.nvm[0] = 1
    elif not button_up.value:
        print("Up Button Pressed")
        microcontroller.nvm[0] = 0
    print(microcontroller.nvm[0])
    is_metric = microcontroller.nvm[0]
else:
    is_metric = False

if is_metric:
    UNITS = "metric"  # can pick 'imperial' or 'metric' as part of URL query
    print("Jumper set to metric")
else:
    UNITS = "imperial"
    print("Jumper set to imperial")

# Use cityname, country code where countrycode is ISO3166 format.
# E.g. "New York, US" or "London, GB"
LOCATION = "Lisbon,PT"
print("Getting weather for {}".format(LOCATION))
# Set up from where we'll be fetching data
DATA_SOURCE = (
    "http://api.openweathermap.org/data/2.5/weather?q=" + LOCATION + "&units=" + UNITS
)
DATA_SOURCE += "&appid=" + getenv("openweather_token")
# You'll need to get a token from openweather.org, looks like 'b6907d289e10d714a6e88b30761fae22'
# it goes in your settings.toml file on a line such as:
# 'openweather_token="your_big_humongous_gigantor_token"',
DATA_LOCATION = []
SCROLL_HOLD_TIME = 0  # set this to hold each line before finishing scroll

# --- Display setup ---
matrix = Matrix()
network.get_local_time()
if UNITS in ("imperial", "metric"):
    gfx = openweather_graphics.OpenWeather_Graphics(
        matrix.display, am_pm=True, units=UNITS
    )

print("gfx loaded")
actualText = None
actualFont = None
actualColor = None
actualSpeed = None
localtime_refresh = None
weather_refresh = None
poppingSwitch = None
switching_delay = 4  # delay for switching between temperature (with icon) and time and date
newText = None
last_text_update = 0

while True:
    nowTime = time.monotonic()
    # only query the online time once per hour (and on first run)
    if (not localtime_refresh) or (time.monotonic() - localtime_refresh) > 3600:
        try:
            print("Getting time from internet!")
            network.get_local_time()
            localtime_refresh = time.monotonic()
        except RuntimeError as e:
            print("Some error occured, retrying! -", e)
            continue

    # only query the weather every 10 minutes (and on first run)
    if (not weather_refresh) or (time.monotonic() - weather_refresh) > 600:
        try:
            value = network.fetch_data(DATA_SOURCE, json_path=(DATA_LOCATION,))
            print("Response is", value)
            gfx.display_weather(value)
            weather_refresh = time.monotonic()
        except RuntimeError as e:
            print("Some error occured, retrying! -", e)
            continue
    if (not poppingSwitch) or (time.monotonic() - poppingSwitch) > switching_delay:
            gfx.pop_next_header()
            poppingSwitch = time.monotonic()

    if (not newText) or (gfx.labelOffScreen() and time.monotonic() - last_text_update > MIN_UPDATE_INTERVAL):
        newText = True
        last_text_update = time.monotonic()
        text, color, speed, font = DesUpdate()
        actualText = text
        actualFont = font
        actualColor = color
        #the speed is set on the site, but "actualSpeed" means delay, so it's "inverted" based upon the used scale on the source
        actualSpeed = 0.11 - speed
        gfx.messageToDisplay(actualText, actualColor, actualFont)
    gfx.scroll(actualSpeed)
    
    if nowTime % 30 == 0:
        #to avoid memory consumption (yes, it happened)
        gc.collect()
    # Pause between labels
    time.sleep(SCROLL_HOLD_TIME)
