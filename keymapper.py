#!/usr/bin/env python3
"""
Keyboard Matrix Mapper for ITE 8291

This script helps discover the key position mapping by lighting
individual matrix positions and asking the user to identify which
physical key lights up and its physical x,y location.

Usage:
    sudo python3 keymapper.py

Requirements:
    pip install pyusb
"""

import json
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

# LED matrix: 8 rows x 16 LEDs per row
# Each LED uses 4 bytes: [padding, R, G, B]
NUM_ROWS = 8
NUM_LEDS = 16  # per row

# Mapping storage: (row, led) -> {key, x, y}
MAPPINGS = {}


class KeyboardMapper:
    def __init__(self):
        self.device = None
        self.ep_out = None
        self._connect()
        self.mappings = {}
        self._load_mappings()

    def _connect(self):
        """Find and connect to the keyboard"""
        self.device = usb.core.find(idVendor=VENDOR_ID, idProduct=PRODUCT_ID)
        if self.device is None:
            raise RuntimeError(
                f"Keyboard not found (looking for {VENDOR_ID:04x}:{PRODUCT_ID:04x})"
            )

        # Detach kernel driver if attached
        for iface in range(2):
            try:
                if self.device.is_kernel_driver_active(iface):
                    self.device.detach_kernel_driver(iface)
            except (usb.core.USBError, NotImplementedError):
                pass

        # Set configuration
        try:
            self.device.set_configuration()
        except usb.core.USBError:
            pass

        # Find EP2 OUT for interrupt transfers
        cfg = self.device.get_active_configuration()
        for intf in cfg:
            for ep in intf:
                if ep.bEndpointAddress == 0x02:  # EP2 OUT
                    self.ep_out = ep
                    break

        if self.ep_out is None:
            raise RuntimeError("Could not find EP2 OUT endpoint")

        print(f"Connected to keyboard {VENDOR_ID:04x}:{PRODUCT_ID:04x}")

    def _load_mappings(self):
        """Load existing mappings from file"""
        try:
            with open('keymap.json', 'r') as f:
                data = json.load(f)
                # Convert string keys back to tuples
                for key, value in data.items():
                    row, led = map(int, key.split(','))
                    self.mappings[(row, led)] = value
                print(f"Loaded {len(self.mappings)} existing mappings from keymap.json")
        except FileNotFoundError:
            print("No existing keymap.json found, starting fresh")
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error loading keymap.json: {e}")

    def _save_mappings(self):
        """Save mappings to file"""
        # Convert tuple keys to strings for JSON
        data = {f"{row},{led}": value for (row, led), value in self.mappings.items()}
        with open('keymap.json', 'w') as f:
            json.dump(data, f, indent=2)
        print(f"Saved {len(self.mappings)} mappings to keymap.json")

    def _send_control(self, data):
        """Send 8-byte HID control transfer"""
        self.device.ctrl_transfer(
            bmRequestType=0x21,
            bRequest=0x09,
            wValue=0x0300,
            wIndex=0x0001,
            data_or_wLength=bytes(data)
        )

    def _enable_perkey_mode(self, brightness=50):
        """Enable per-key RGB mode"""
        # Effect 0x33 = per-key mode
        self._send_control([0x08, 0x02, 0x33, 0x00, brightness, 0x00, 0x00, 0x00])
        # State sync for 8 rows
        self._send_control([0x12, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00, 0x00])

    def _send_frame(self, frame_data):
        """Send 8x64 byte frame via interrupt transfers"""
        for row_data in frame_data:
            self.ep_out.write(row_data)

    def _create_frame(self, lit_positions):
        """Create frame with specific positions lit

        Uses 4-byte format: [padding, R, G, B] per LED
        """
        frame = [bytearray(64) for _ in range(8)]
        for row, led, r, g, b in lit_positions:
            if 0 <= row < NUM_ROWS and 0 <= led < NUM_LEDS:
                base = led * 4
                frame[row][base + 1] = r  # RED
                frame[row][base + 2] = g  # GREEN
                frame[row][base + 3] = b  # BLUE
        return frame

    def light_position(self, row, led, r=255, g=255, b=255):
        """Light a single LED position"""
        self._enable_perkey_mode()
        frame = self._create_frame([(row, led, r, g, b)])
        self._send_frame(frame)

    def light_all_off(self):
        """Turn off all LEDs"""
        self._enable_perkey_mode()
        frame = self._create_frame([])
        self._send_frame(frame)

    def scan_all_positions(self):
        """Interactively scan all LED positions"""
        print("\n" + "=" * 60)
        print("KEYBOARD LED MAPPER")
        print("=" * 60)
        print(f"\nScanning {NUM_ROWS} rows x {NUM_LEDS} LEDs = {NUM_ROWS * NUM_LEDS} positions")
        print("\nFor each lit LED, enter:")
        print("  - Key name (e.g., 'esc', 'a', 'f1', 'space')")
        print("  - Physical X position (0 = leftmost)")
        print("  - Physical Y position (0 = top row)")
        print("\nCommands:")
        print("  Enter     = skip (no key lit)")
        print("  :q        = quit and save")
        print("  :b        = go back one position")
        print()

        positions = [(row, led) for row in range(NUM_ROWS) for led in range(NUM_LEDS)]
        i = 0

        while i < len(positions):
            row, led = positions[i]
            pos = (row, led)

            # Show if already mapped
            if pos in self.mappings:
                m = self.mappings[pos]
                print(f"[{i+1:3d}/{len(positions)}] Row {row}, LED {led:2d}: "
                      f"Already mapped to '{m['key']}' at ({m['x']},{m['y']})")
                print("  Press Enter to keep, or enter new key name to remap:")

            # Light this position
            self.light_position(row, led)

            # Get key name
            prompt = f"[{i+1:3d}/{len(positions)}] Row {row}, LED {led:2d} - Key name: "
            key_name = input(prompt).strip()

            if key_name == ':q':
                print("\nSaving and quitting...")
                break
            elif key_name == ':b' and i > 0:
                i -= 1
                continue
            elif key_name == '' and pos in self.mappings:
                # Keep existing mapping
                i += 1
                continue
            elif key_name == '':
                # Skip unmapped position
                print("  -> Skipped (no key)")
                i += 1
                continue

            # Get X position
            try:
                x = int(input(f"  Physical X (column, 0=left): ").strip())
            except ValueError:
                print("  Invalid X, skipping")
                continue

            # Get Y position
            try:
                y = int(input(f"  Physical Y (row, 0=top): ").strip())
            except ValueError:
                print("  Invalid Y, skipping")
                continue

            # Store mapping
            self.mappings[pos] = {'key': key_name, 'x': x, 'y': y}
            print(f"  -> Mapped '{key_name}' at physical ({x},{y})")

            i += 1

        # Turn off and save
        self.light_all_off()
        self._save_mappings()

    def print_mapping(self):
        """Print current mapping in various formats"""
        if not self.mappings:
            print("No mappings yet")
            return

        print("\n" + "=" * 60)
        print("CURRENT KEY MAPPING")
        print("=" * 60)

        # Group by physical position
        by_physical = {}
        for (row, led), m in self.mappings.items():
            by_physical[(m['x'], m['y'])] = {'row': row, 'led': led, 'key': m['key']}

        print("\n# Sorted by physical position (x, y):\n")
        for (x, y), info in sorted(by_physical.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            print(f"  ({x:2d},{y:2d}) '{info['key']:12s}' -> data ({info['row']},{info['led']:2d})")

        print("\n# Python dict for keyleds.py:\n")
        print("KEY_RGB_MAP = {")
        for (row, led), m in sorted(self.mappings.items()):
            print(f"    '{m['key']}': ({row}, {led}),  # physical ({m['x']},{m['y']})")
        print("}")

    def demo_mapped_keys(self):
        """Light up all mapped keys in sequence"""
        if not self.mappings:
            print("No mappings yet")
            return

        print("\nDemo: Lighting mapped keys...")
        for (row, led), m in sorted(self.mappings.items()):
            print(f"  '{m['key']}' at ({m['x']},{m['y']}): data row {row}, LED {led}")
            self.light_position(row, led, 255, 0, 0)  # Red
            time.sleep(0.3)
        self.light_all_off()


def main():
    print("ITE 8291 Keyboard LED Mapper")
    print("-" * 40)

    try:
        mapper = KeyboardMapper()
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        print("Try running with sudo.", file=sys.stderr)
        return 1

    while True:
        mapped = len(mapper.mappings)
        total = NUM_ROWS * NUM_LEDS
        print(f"\nMapped: {mapped}/{total} positions")
        print("\nOptions:")
        print("  1. Scan all positions (interactive)")
        print("  2. Light single position")
        print("  3. Demo mapped keys")
        print("  4. Print current mapping")
        print("  5. Turn off all LEDs")
        print("  q. Quit")

        choice = input("\nChoice: ").strip().lower()

        if choice == '1':
            mapper.scan_all_positions()
        elif choice == '2':
            try:
                r = int(input("Row (0-7): "))
                l = int(input("LED (0-15): "))
                mapper.light_position(r, l)
                input("Press Enter to turn off...")
                mapper.light_all_off()
            except ValueError:
                print("Invalid input")
        elif choice == '3':
            mapper.demo_mapped_keys()
        elif choice == '4':
            mapper.print_mapping()
        elif choice == '5':
            mapper.light_all_off()
            print("All LEDs off")
        elif choice == 'q':
            mapper.light_all_off()
            break

    return 0


if __name__ == '__main__':
    sys.exit(main())
