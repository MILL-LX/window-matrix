# SPDX-FileCopyrightText: 2020 John Park for Adafruit Industries
#
# SPDX-License-Identifier: MIT
##CÓDIGO 1
import time
import displayio
import rtc
import gc

from adafruit_display_text.label import Label
from adafruit_bitmap_font import bitmap_font

TEMP_COLOR = 0xFFA800
MAIN_COLOR = 0x9000FF  # weather condition
WAITING_COLOR = 0xCCCCCC
TIME_COLOR = 0xA020F0
DATE_COLOR = 0x00FF00
ETB = 8
ONLY_ELEMENT = 0


cwd = ("/" + __file__).rsplit("/", 1)[
    0
]  # the current working directory (where this file is)

arial12 = cwd + "/fonts/Arial-12.bdf"
arial14 = cwd + "/fonts/Arial-14.bdf"
notosans10 = cwd + "/fonts/NotoSans-Medium-strip-10px.bdf"
ie9_font = cwd + "/fonts/ie9.bdf"


icon_spritesheet = cwd + "/images/weather-icons.bmp"
icon_width = 16
icon_height = 16
scrolling_text_height = 24
switching_delay = 4  # delay for switching between temperature (with icon) and time display

month_names = [
    "JAN", "FEB", "MAR", "APR", "MAY", "JUN",
    "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"
]


class OpenWeather_Graphics(displayio.Group):
    def __init__(
            self,
            display,
            *,   
            am_pm=True,
            units="imperial"
    ):
        super().__init__()
        self.am_pm = am_pm
        if units == "metric":
            self.celsius = True
            self.meters_speed = True
        else:
            self.celsius = False
            self.meters_speed = False
        self.display = display

        splash = displayio.Group()
        background = displayio.OnDiskBitmap("/images/loading.bmp")
        bg_sprite = displayio.TileGrid(background, pixel_shader=background.pixel_shader)

        splash.append(bg_sprite)
        display.root_group = splash
        
        self.root_group = displayio.Group()
        self.root_group.append(self)
        self._icon_group = displayio.Group()
        self._icon_group.x = 2
        self._icon_group.y = 2
        #self.append(self._icon_group)
        self._text_group = displayio.Group()
        self.append(self._text_group)
        self._scrolling_group = displayio.Group()
        self._scrolling_group.y = 22
        self._scrolling_group.x = display.width  # Start off-screen to the right
        self.append(self._scrolling_group)
        self._popping_group = displayio.Group()
        self.append(self._popping_group)
        self._icon_temp_group = displayio.Group()
        self._icon_temp_group.append(self._icon_group)
        #self.append(self._icon_temp_group)
        

        # The label index we're currently scrolling
        self._current_label = None
        # The label index we're currently popping
        self._current_header_index = None

        # Load the icon sprite sheet
        icons = displayio.OnDiskBitmap(icon_spritesheet)
        self._icon_sprite = displayio.TileGrid(
            icons,
            pixel_shader=icons.pixel_shader,
            tile_width=icon_width,
            tile_height=icon_height
        )

        self.set_icon(None)
        self._scrolling_texts = []
        self._popping_elements = [self._icon_temp_group]
        #popping_elements = [icon_temp_group, date_text, time_text]

        self.arial12 = bitmap_font.load_font(arial12)
        #self.arial14 = bitmap_font.load_font(arial14)
        self.ie9_font = bitmap_font.load_font(ie9_font)
        self.notosans10 = bitmap_font.load_font(notosans10)
        #self.verdana6 = bitmap_font.load_font(verdana6)
        glyphs = b"0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-,.: "
        self.arial12.load_glyphs(glyphs)
        #self.arial14.load_glyphs(glyphs)
        self.ie9_font.load_glyphs(glyphs)
        self.notosans10.load_glyphs(glyphs)
        #self.verdana6.load_glyphs(glyphs)
        self.notosans10.load_glyphs(("°",))  # a non-ascii character we need for sure
        self.ie9_font.load_glyphs(("°",))  # a non-ascii character we need for sure

        #self.city_text = None

        self.message_text = Label(self.arial12)
        self._scrolling_group.append(self.message_text)
        self._scrolling_texts.append(self.message_text)
        #self._scrolling_texts.append(self.message_text)

        self.temp_text = Label(self.ie9_font)
        self.temp_text.x = 25
        self.temp_text.y = 9
        self.temp_text.color = TEMP_COLOR
        self._icon_temp_group.append(self.temp_text)
        #self._text_group.append(self.temp_text)

        self.date_text = Label(self.ie9_font)
        self.date_text.x = 6
        self.date_text.y = 9
        self.date_text.color = DATE_COLOR
        self._popping_elements.append(self.date_text)

        self.time_text = Label(self.ie9_font)
        self.time_text.x = 10
        self.time_text.y = 9
        self.time_text.color = TIME_COLOR
        self._popping_elements.append(self.time_text)
        
        for element in self._popping_elements:
            element.hidden = True  # Hide all elements initially
            if element not in self._popping_group:
                self._popping_group.append(element)  # Add them to the popping group   
        
        self.display.root_group = self.root_group

    def messageToDisplay(self, messageText: str, colorText: str, fontText: str):
        gc.collect()  # Collect garbage to free memory
        """Display a message on the screen."""
  
        if fontText == "ie9":
            font = self.ie9_font
        elif fontText == "NotoSans10":
            font = self.notosans10
        else:
            font = self.arial12

        self.message_text._update_text(messageText)
        self.message_text.color = colorText
        self.message_text.font = font
        
        #ip fixo 60
    def setTimeDisplay(self, time_struct):
        self.time_text._update_text("{hour:02d}:{minute:02d}".format(hour=time_struct.tm_hour, minute=time_struct.tm_min))

    def setDateDisplay(self, time_struct):
        """Display the current date.""" 
        self.date_text._update_text("{month} {day:02d}".format(month=month_names[time_struct.tm_mon - 1], day=time_struct.tm_mday))

    def display_weather(self, weather):
        # set the icon
        self.set_icon(weather["weather"][0]["icon"])

        temperature = int(round(weather["main"]["temp"], 0))
        print(temperature)
        if self.celsius:
            self.temp_text._update_text("{temperature}°C".format(temperature=temperature))
        else:
            self.temp_text._update_text("{temperature}°F".format(temperature=temperature))

        # set the time and date
        nowTime = rtc.RTC().datetime
        self.setTimeDisplay(nowTime)
        self.setDateDisplay(nowTime)
        #print(self._popping_elements)
        
            
    def set_icon(self, icon_name):
        """Use icon_name to get the position of the sprite and update
        the current icon.

        :param icon_name: The icon name returned by openweathermap

        Format is always 2 numbers followed by 'd' or 'n' as the 3rd character
        """

        icon_map = ("01", "02", "03", "04", "09", "10", "11", "13", "50")

        print("Set icon to", icon_name)
        if self._icon_group:
            self._icon_group.pop()
        if icon_name is not None:
            row = None
            for index, icon in enumerate(icon_map):
                if icon == icon_name[0:2]:
                    row = index
                    break
            column = 0
            if icon_name[2] == "n":
                column = 1
            if row is not None:
                self._icon_sprite[0] = (row * 2) + column
                self._icon_group.append(self._icon_sprite)

        
        # By blocking other code we will never leave the label half way scrolled
    def scroll(self, scroll_delay):
        self._scrolling_group.y = 22
        text_width = self._scrolling_texts[ONLY_ELEMENT].bounding_box[2]
        """scroll the current label off the screen and set the next label to scroll in"""
        if self._scrolling_group.x < - text_width:
            # If the current label is off screen, reset the position with added value for smoother scrolling
            self._scrolling_group.x = self.display.width + ETB
        else:
            # Otherwise, scroll the current label off the screen
            self._scrolling_group.x -= 1
            time.sleep(scroll_delay)
   
    
    def pop_next_header(self):
        """Pop the next group to display."""
        futurePrevious = self._popping_elements[self._current_header_index] if self._current_header_index is not None else None
        if futurePrevious is not None:
            futurePrevious.hidden = True  # Hide the previous element

        self._current_header_index = (self._current_header_index + 1) % len(self._popping_elements) if self._current_header_index is not None else 0
         
        if len(self._popping_elements) - self._current_header_index == 1:
            self.updateTime()        
           
        current_element = self._popping_elements[self._current_header_index]
        current_element.hidden = False  # Make sure it's not hidden
    
    def updateTime(self):
        """Update the time_struct."""
        updatedTime = rtc.RTC().datetime
        self.setTimeDisplay(updatedTime)
        self.setDateDisplay(updatedTime)
        
    def labelOffScreen(self):
        """Return if the scrolling group is off screen."""
        return (self._scrolling_group.x < -self._scrolling_texts[ONLY_ELEMENT].bounding_box[2])

