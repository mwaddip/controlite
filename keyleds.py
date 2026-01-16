#!/usr/bin/env python3
"""
ITE 8291 Keyboard RGB Controller

Controls per-key RGB lighting on ITE 8291 keyboards (048d:600b).
The keyboard uses RGB channel multiplexing where some keys share
blue channel positions with adjacent keys.

Usage:
    keyleds on                      Turn on with default effect
    keyleds off                     Turn off
    keyleds color red               Set all keys to red
    keyleds color "#ff5500"         Set all keys to orange
    keyleds key wasd red            Set WASD keys to red
    keyleds key esc,f1,f2 blue      Set specific keys to blue
    keyleds effect rainbow          Use built-in rainbow effect
    keyleds brightness 50           Set brightness (0-100)
"""

import argparse
import sys
import time

try:
    import usb.core
    import usb.util
except ImportError:
    print("Error: pyusb not installed. Run: pip install pyusb", file=sys.stderr)
    sys.exit(1)

# Device IDs
VENDOR_ID = 0x048d
PRODUCT_ID = 0x600b

# Keyboard LED matrix mapping
# Format: key_name -> (data_row, led_index)
#
# See ITE8291_PROTOCOL.md for complete protocol documentation.
#
# DATA STRUCTURE (COLUMN-MAJOR):
#   - 8 data rows × 16 LEDs per row = 128 LED positions
#   - Each LED uses 4 bytes: [padding=0, RED, GREEN, BLUE]
#   - 64 bytes per data row (16 LEDs × 4 bytes)
#
# COORDINATE MAPPING (INVERTED FROM PHYSICAL):
#   - Data Row    → Physical X (keyboard column, left to right)
#   - LED Index   → Physical Y (keyboard row, top to bottom)
#
# Physical keyboard layout reference:
#   x=0..19 (columns, left to right)
#   y=0 Function row | y=1 Number row | y=2 QWERTY row
#   y=3 Home row     | y=4 Shift row  | y=5 Bottom row | y=6 Arrows
#
KEY_RGB_MAP = {
    # =================================================================
    # DATA ROW 0 — Physical columns x=0 to x=1
    # =================================================================
    'lctrl': (0, 0),         # x=0, y=5
    'ctrl': (0, 0),
    'capslock': (0, 2),      # x=0, y=3
    'caps': (0, 2),
    'tab': (0, 3),           # x=0, y=2
    '`': (0, 4),             # x=0, y=1 (backtick)
    'backtick': (0, 4),
    'esc': (0, 5),           # x=0, y=0
    'escape': (0, 5),
    'lshift': (0, 7),        # x=0, y=4
    'shift': (0, 7),
    '1': (0, 10),            # x=1, y=1
    'f1': (0, 11),           # x=1, y=0
    'fn': (0, 12),           # x=1, y=5
    '\\': (0, 13),           # x=1, y=4 (ISO left backslash)
    'backslash': (0, 13),
    'a': (0, 14),            # x=1, y=3
    'q': (0, 15),            # x=1, y=2

    # =================================================================
    # DATA ROW 1 — Physical columns x=2 to x=4
    # =================================================================
    '2': (1, 0),             # x=2, y=1
    'f2': (1, 1),            # x=2, y=0
    'lwin': (1, 2),          # x=2, y=5
    'win': (1, 2),
    'windows': (1, 2),
    'super': (1, 2),
    'z': (1, 3),             # x=2, y=4
    's': (1, 4),             # x=2, y=3
    'w': (1, 5),             # x=2, y=2
    '3': (1, 6),             # x=3, y=1
    'f3': (1, 7),            # x=3, y=0
    'lalt': (1, 8),          # x=3, y=5
    'x': (1, 9),             # x=3, y=4
    'd': (1, 10),            # x=3, y=3
    'e': (1, 11),            # x=3, y=2
    '4': (1, 12),            # x=4, y=1
    'f4': (1, 13),           # x=4, y=0
    'c': (1, 15),            # x=4, y=4

    # =================================================================
    # DATA ROW 2 — Physical columns x=4 to x=7
    # =================================================================
    'f': (2, 0),             # x=4, y=3
    'r': (2, 1),             # x=4, y=2
    '5': (2, 2),             # x=5, y=1
    'f5': (2, 3),            # x=5, y=0
    'v': (2, 5),             # x=5, y=4
    'g': (2, 6),             # x=5, y=3
    't': (2, 7),             # x=5, y=2
    '6': (2, 8),             # x=6, y=1
    'f6': (2, 9),            # x=6, y=0
    'space': (2, 10),        # x=4, y=5 (spans multiple columns)
    'spacebar': (2, 10),
    'b': (2, 11),            # x=6, y=4
    'h': (2, 12),            # x=6, y=3
    'y': (2, 13),            # x=6, y=2
    '7': (2, 14),            # x=7, y=1
    'f7': (2, 15),           # x=7, y=0

    # =================================================================
    # DATA ROW 3 — Physical columns x=7 to x=9
    # =================================================================
    'n': (3, 1),             # x=7, y=4
    'j': (3, 2),             # x=7, y=3
    'u': (3, 3),             # x=7, y=2
    '8': (3, 4),             # x=8, y=1
    'f8': (3, 5),            # x=8, y=0
    'm': (3, 7),             # x=8, y=4
    'k': (3, 8),             # x=8, y=3
    'i': (3, 9),             # x=8, y=2
    '9': (3, 10),            # x=9, y=1
    'f9': (3, 11),           # x=9, y=0
    'altgr': (3, 12),        # x=5, y=5
    ',': (3, 13),            # x=9, y=4
    'comma': (3, 13),
    'l': (3, 14),            # x=9, y=3
    'o': (3, 15),            # x=9, y=2

    # =================================================================
    # DATA ROW 4 — Physical columns x=10 to x=12
    # =================================================================
    '0': (4, 0),             # x=10, y=1
    'f10': (4, 1),           # x=10, y=0
    '.': (4, 3),             # x=10, y=4
    'period': (4, 3),
    'dot': (4, 3),
    ';': (4, 4),             # x=10, y=3
    'semicolon': (4, 4),
    'p': (4, 5),             # x=10, y=2
    '-': (4, 6),             # x=11, y=1
    'minus': (4, 6),
    'f11': (4, 7),           # x=11, y=0
    'rctrl': (4, 8),         # x=6, y=5
    '/': (4, 9),             # x=11, y=4
    'slash': (4, 9),
    "'": (4, 10),            # x=11, y=3
    'quote': (4, 10),
    '[': (4, 11),            # x=11, y=2
    'lbracket': (4, 11),
    '=': (4, 12),            # x=12, y=1
    'equals': (4, 12),
    'f12': (4, 13),          # x=12, y=0
    'left': (4, 14),         # x=0, y=6 (arrow)
    'leftarrow': (4, 14),

    # =================================================================
    # DATA ROW 5 — Physical columns x=12 to x=15
    # =================================================================
    'right \\': (5, 0),      # x=12, y=3 (ISO right backslash)
    ']': (5, 1),             # x=12, y=2
    'rbracket': (5, 1),
    'sc': (5, 3),            # x=13, y=0 (screen key)
    'up': (5, 4),            # x=7, y=5 (arrow, between keys)
    'uparrow': (5, 4),
    'rshift': (5, 5),        # x=12, y=4
    'enter': (5, 7),         # x=13, y=2
    'return': (5, 7),
    'backspace': (5, 8),     # x=13, y=1
    'prtsc': (5, 9),         # x=14, y=0
    'printscreen': (5, 9),
    'right': (5, 10),        # x=2, y=6 (arrow)
    'rightarrow': (5, 10),
    'num1': (5, 11),         # x=13, y=4
    'num4': (5, 12),         # x=13, y=3
    'num7': (5, 13),         # x=14, y=2
    'numlock': (5, 14),      # x=14, y=1
    'del': (5, 15),          # x=15, y=0
    'delete': (5, 15),

    # =================================================================
    # DATA ROW 6 — Physical columns x=8 to x=17 (numpad area)
    # =================================================================
    'num0': (6, 0),          # x=8, y=5
    'num2': (6, 1),          # x=14, y=4
    'num5': (6, 2),          # x=14, y=3
    'num8': (6, 3),          # x=15, y=2
    'num/': (6, 4),          # x=15, y=1
    'numdiv': (6, 4),
    'home': (6, 5),          # x=16, y=0
    'num.': (6, 6),          # x=9, y=5
    'numdot': (6, 6),
    'num3': (6, 7),          # x=15, y=4
    'num6': (6, 8),          # x=15, y=3
    'num9': (6, 9),          # x=15, y=2
    'num*': (6, 10),         # x=16, y=1
    'nummul': (6, 10),
    'pgup': (6, 11),         # x=17, y=0
    'pageup': (6, 11),
    'down': (6, 12),         # x=1, y=6 (arrow)
    'downarrow': (6, 12),
    'numenter': (6, 13),     # x=16, y=4
    'num+': (6, 15),         # x=17, y=2
    'numplus': (6, 15),

    # =================================================================
    # DATA ROW 7 — Physical columns x=17 to x=19
    # =================================================================
    'num-': (7, 0),          # x=17, y=1
    'numminus': (7, 0),
    'pgdn': (7, 1),          # x=18, y=0
    'pagedown': (7, 1),
    'end': (7, 7),           # x=19, y=0
}

# Key groups for convenience
KEY_GROUPS = {
    'wasd': ['w', 'a', 's', 'd'],
    'arrows': ['up', 'down', 'left', 'right'],
    'fkeys': ['f1', 'f2', 'f3', 'f4', 'f5', 'f6', 'f7', 'f8', 'f9', 'f10', 'f11', 'f12'],
    'numbers': ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0'],
    'numpad': ['num0', 'num1', 'num2', 'num3', 'num4', 'num5', 'num6', 'num7', 'num8', 'num9',
               'numplus', 'numminus', 'nummul', 'numdiv', 'numdot', 'numenter', 'numlock'],
    'modifiers': ['lctrl', 'rctrl', 'lshift', 'rshift', 'lalt', 'altgr', 'win', 'capslock'],
}

# Named colors
COLORS = {
    'red': (255, 0, 0),
    'green': (0, 255, 0),
    'blue': (0, 0, 255),
    'yellow': (255, 255, 0),
    'cyan': (0, 255, 255),
    'magenta': (255, 0, 255),
    'orange': (255, 128, 0),
    'purple': (128, 0, 255),
    'pink': (255, 105, 180),
    'white': (255, 255, 255),
    'off': (0, 0, 0),
    'black': (0, 0, 0),
}

# Built-in effects
EFFECTS = {
    'monocolor': 0x01,
    'breathing': 0x02,
    'wave': 0x03,
    'reactive': 0x04,
    'rainbow': 0x05,
    'ripple': 0x06,
    'marquee': 0x09,
    'raindrop': 0x0A,
    'aurora': 0x0E,
    'spark': 0x11,
}


class KeyboardRGB:
    """Controller for ITE 8291 keyboard RGB lighting"""

    def __init__(self):
        self.device = None
        self.ep_out = None
        self.frame = [bytearray(64) for _ in range(8)]
        self._connect()

    def _connect(self):
        """Connect to the keyboard"""
        self.device = usb.core.find(idVendor=VENDOR_ID, idProduct=PRODUCT_ID)
        if self.device is None:
            raise RuntimeError(f"Keyboard not found ({VENDOR_ID:04x}:{PRODUCT_ID:04x})")

        # Detach kernel driver
        for iface in range(2):
            try:
                if self.device.is_kernel_driver_active(iface):
                    self.device.detach_kernel_driver(iface)
            except (usb.core.USBError, NotImplementedError):
                pass

        try:
            self.device.set_configuration()
        except usb.core.USBError:
            pass

        # Find EP2 OUT
        cfg = self.device.get_active_configuration()
        for intf in cfg:
            for ep in intf:
                if ep.bEndpointAddress == 0x02:
                    self.ep_out = ep
                    break

    def _send_ctrl(self, data):
        """Send HID control transfer"""
        self.device.ctrl_transfer(0x21, 0x09, 0x0300, 0x0001, bytes(data))

    def _send_frame(self):
        """Send RGB frame via interrupt transfers"""
        for row_data in self.frame:
            self.ep_out.write(row_data)

    def _enable_perkey(self, brightness=50):
        """Enable per-key RGB mode"""
        self._send_ctrl([0x08, 0x02, 0x33, 0x00, brightness, 0x00, 0x00, 0x00])
        self._send_ctrl([0x12, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00, 0x00])

    def clear_frame(self):
        """Clear the RGB frame (all keys off)"""
        self.frame = [bytearray(64) for _ in range(8)]

    def set_key_color(self, key, r, g, b):
        """Set a single key's color using 4-byte stride format

        Format: Each LED uses 4 bytes [padding, R, G, B]
        LED position 'col' maps to base offset col * 4
        """
        key = key.lower()
        if key not in KEY_RGB_MAP:
            return False

        row, col = KEY_RGB_MAP[key]
        if not (0 <= row < 8 and 0 <= col < 16):  # 16 LEDs per row
            return False

        base = col * 4
        self.frame[row][base + 1] = r  # RED
        self.frame[row][base + 2] = g  # GREEN
        self.frame[row][base + 3] = b  # BLUE

        return True

    def set_all_keys(self, r, g, b):
        """Set all keys to the same color"""
        self.clear_frame()
        for key in KEY_RGB_MAP:
            self.set_key_color(key, r, g, b)

    def fill_all(self, r, g, b):
        """Fill ALL LED positions with a color (ignores key mapping)

        Uses 4-byte stride format discovered from PCAP analysis:
        Each LED uses 4 bytes: [padding, R, G, B]
        - Byte 0, 4, 8...: padding (always 0)
        - Byte 1, 5, 9...: RED channel
        - Byte 2, 6, 10...: GREEN channel
        - Byte 3, 7, 11...: BLUE channel
        """
        self.clear_frame()
        for row in range(8):
            for led in range(16):  # 16 LEDs per row (64 bytes / 4)
                base = led * 4
                self.frame[row][base + 1] = r  # RED
                self.frame[row][base + 2] = g  # GREEN
                self.frame[row][base + 3] = b  # BLUE

    def apply(self, brightness=50):
        """Apply the current frame to the keyboard"""
        self._enable_perkey(brightness)
        self._send_frame()

    def off(self):
        """Turn off all LEDs"""
        self._send_ctrl([0x12, 0x00, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00])
        self._send_ctrl([0x08, 0x05, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00])

    def set_effect(self, effect, speed=5, brightness=50, direction=0):
        """Set a built-in effect"""
        if effect not in EFFECTS:
            raise ValueError(f"Unknown effect: {effect}")

        self._send_ctrl([0x12, 0x00, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00])
        self._send_ctrl([0x08, 0x02, EFFECTS[effect], speed, brightness, 0x08, direction, 0x00])


def parse_color(color_str):
    """Parse color from name or hex code"""
    color_str = color_str.lower().strip()

    if color_str in COLORS:
        return COLORS[color_str]

    if color_str.startswith('#'):
        color_str = color_str[1:]

    if len(color_str) == 6:
        try:
            r = int(color_str[0:2], 16)
            g = int(color_str[2:4], 16)
            b = int(color_str[4:6], 16)
            return (r, g, b)
        except ValueError:
            pass

    raise ValueError(f"Unknown color: {color_str}")


def parse_keys(keys_str):
    """Parse key list from string"""
    keys = []
    for part in keys_str.lower().split(','):
        part = part.strip()
        if part in KEY_GROUPS:
            keys.extend(KEY_GROUPS[part])
        elif part in KEY_RGB_MAP:
            keys.append(part)
        else:
            print(f"Warning: Unknown key '{part}'", file=sys.stderr)
    return keys


def main():
    parser = argparse.ArgumentParser(description='ITE 8291 Keyboard RGB Controller')
    subparsers = parser.add_subparsers(dest='command')

    # on
    subparsers.add_parser('on', help='Turn on with rainbow effect')

    # off
    subparsers.add_parser('off', help='Turn off LEDs')

    # color
    color_p = subparsers.add_parser('color', help='Set all keys to a color')
    color_p.add_argument('color', help='Color name or hex code')
    color_p.add_argument('-b', '--brightness', type=int, default=50)

    # fill (for testing - fills ALL LED positions)
    fill_p = subparsers.add_parser('fill', help='Fill ALL LED positions (test mode)')
    fill_p.add_argument('color', help='Color name or hex code')
    fill_p.add_argument('-b', '--brightness', type=int, default=50)

    # key
    key_p = subparsers.add_parser('key', help='Set specific keys')
    key_p.add_argument('keys', help='Key names (comma-separated) or group (wasd, arrows, etc)')
    key_p.add_argument('color', help='Color name or hex code')
    key_p.add_argument('-b', '--brightness', type=int, default=50)

    # effect
    effect_p = subparsers.add_parser('effect', help='Set built-in effect')
    effect_p.add_argument('effect', choices=list(EFFECTS.keys()))
    effect_p.add_argument('-s', '--speed', type=int, default=5)
    effect_p.add_argument('-b', '--brightness', type=int, default=50)
    effect_p.add_argument('-d', '--direction', type=int, default=0)

    # brightness
    bright_p = subparsers.add_parser('brightness', help='Set brightness')
    bright_p.add_argument('level', type=int, help='0-100')

    # list
    subparsers.add_parser('list', help='List available keys and colors')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    if args.command == 'list':
        print("Colors:", ', '.join(COLORS.keys()))
        print("\nKey groups:", ', '.join(KEY_GROUPS.keys()))
        print("\nEffects:", ', '.join(EFFECTS.keys()))
        print("\nKeys:", ', '.join(sorted(set(KEY_RGB_MAP.keys()))))
        return 0

    try:
        kb = KeyboardRGB()

        if args.command == 'on':
            kb.set_effect('rainbow')
            print("Rainbow effect enabled")

        elif args.command == 'off':
            kb.off()
            print("LEDs off")

        elif args.command == 'color':
            r, g, b = parse_color(args.color)
            kb.set_all_keys(r, g, b)
            kb.apply(args.brightness)
            print(f"All keys set to RGB({r},{g},{b})")

        elif args.command == 'fill':
            r, g, b = parse_color(args.color)
            kb.fill_all(r, g, b)
            kb.apply(args.brightness)
            print(f"ALL LEDs filled with RGB({r},{g},{b}) - test mode")

        elif args.command == 'key':
            r, g, b = parse_color(args.color)
            keys = parse_keys(args.keys)
            kb.clear_frame()
            for key in keys:
                kb.set_key_color(key, r, g, b)
            kb.apply(args.brightness)
            print(f"Keys {', '.join(keys)} set to RGB({r},{g},{b})")

        elif args.command == 'effect':
            kb.set_effect(args.effect, args.speed, args.brightness, args.direction)
            print(f"Effect: {args.effect}")

        elif args.command == 'brightness':
            kb.set_effect('monocolor', brightness=args.level)
            print(f"Brightness: {args.level}")

        return 0

    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except usb.core.USBError as e:
        print(f"USB Error: {e}", file=sys.stderr)
        print("Try running with sudo", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
