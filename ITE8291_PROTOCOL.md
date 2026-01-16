# ITE 8291 Keyboard RGB LED Protocol Documentation

This document describes the USB protocol and data structures for controlling per-key RGB lighting on ITE 8291 keyboard controllers (USB ID `048d:600b`).

## Table of Contents

1. [Quick Reference: Command IDs](#quick-reference-command-ids)
2. [USB Device Information](#usb-device-information)
3. [Communication Overview](#communication-overview)
4. [Control Commands](#control-commands)
   - [Enable Per-Key RGB Mode](#command-enable-per-key-rgb-mode)
   - [State Sync](#command-state-sync-prepare-for-data)
   - [Turn Off LEDs](#command-turn-off-leds)
   - [Set Built-in Effect](#command-set-built-in-effect)
   - [Set Brightness](#command-set-brightness)
   - [Get Current Effect](#command-get-current-effect)
   - [Get Firmware Version](#command-get-firmware-version)
   - [Set Palette Color](#command-set-palette-color)
   - [Freeze Animation](#command-freeze-animation)
5. [LED Data Frame Structure](#led-data-frame-structure)
6. [Physical to Data Mapping](#physical-to-data-mapping)
7. [Complete Key Mapping Table](#complete-key-mapping-table)
8. [Example Implementation](#example-implementation)
9. [Notes and Caveats](#notes-and-caveats)
10. [Linux udev Rules](#linux-udev-rules)

---

## Quick Reference: Command IDs

| Command ID | Name | Description |
|------------|------|-------------|
| `0x08` | SET_EFFECT | Set lighting effect/mode |
| `0x09` | SET_BRIGHTNESS | Set global brightness |
| `0x12` | STATE_SYNC | Prepare for data transfer |
| `0x14` | SET_PALETTE_COLOR | Customize preset colors |
| `0x16` | SET_ROW_INDEX | Select row for data (alternate protocol) |
| `0x80` | GET_FW_VERSION | Query firmware version |
| `0x88` | GET_EFFECT | Query current effect settings |

---

## USB Device Information

| Property | Value |
|----------|-------|
| Vendor ID | `0x048d` |
| Product ID | `0x600b` |
| Interface | 1 (HID) |
| Control Endpoint | EP0 (HID Feature Reports) |
| Data Endpoint | EP2 OUT (Interrupt Transfer) |

---

## Communication Overview

Controlling the keyboard LEDs requires two types of USB transfers:

1. **Control Transfers** (8 bytes): Used to set modes, effects, and synchronization
2. **Interrupt Transfers** (64 bytes × 8): Used to send RGB color data for all LEDs

### Basic Sequence

```
1. Send control command to enable per-key RGB mode
2. Send control command to prepare for data (state sync)
3. Send 8 interrupt transfers (64 bytes each) containing LED color data
```

---

## Control Commands

Control commands are sent via HID Feature Reports using USB control transfers.

### USB Control Transfer Parameters

| Parameter | Value |
|-----------|-------|
| bmRequestType | `0x21` (Host-to-device, Class, Interface) |
| bRequest | `0x09` (HID SET_REPORT) |
| wValue | `0x0300` (Feature Report, Report ID 0) |
| wIndex | `0x0001` (Interface 1) |
| Data Length | 8 bytes |

### Command: Enable Per-Key RGB Mode

Enables the per-key color mode where individual LED colors can be set.

```
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x08  0x02  0x33  0x00  BR    0x00  0x00  0x00

BR = Brightness (0-50, where 50 is maximum)
```

### Command: State Sync (Prepare for Data)

Prepares the keyboard to receive LED data. Must be sent before the data frame.

```
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x12  0x00  0x00  0x08  0x00  0x00  0x00  0x00

The 0x08 indicates 8 data rows will follow.
```

### Command: Turn Off LEDs

Turns off all LEDs and exits any active mode.

```
# First command - prepare state
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x12  0x00  0x03  0x00  0x00  0x00  0x00  0x00

# Second command - turn off
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x08  0x05  0x00  0x00  0x00  0x00  0x00  0x00
```

### Command: Set Built-in Effect

Sets one of the keyboard's built-in lighting effects.

```
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x08  0x02  EFF   SPD   BR    CLR   DIR   SAVE

0x08 = Command ID (SET_EFFECT)
0x02 = Control code (apply effect)
EFF  = Effect ID (see table below)
SPD  = Speed (1-10, where 1=fastest, 10=slowest; 11=frozen)
BR   = Brightness (0-50)
CLR  = Color selection (see color table)
DIR  = Direction OR Reactive flag (depends on effect)
SAVE = Save to device (0=temporary, 1=persistent)
```

#### Effect IDs

| ID | Name | Parameters Used |
|----|------|-----------------|
| `0x01` | Monocolor | brightness, color |
| `0x02` | Breathing | speed, brightness, color |
| `0x03` | Wave | speed, brightness, direction |
| `0x04` | Random | speed, brightness, color, reactive |
| `0x05` | Rainbow | brightness |
| `0x06` | Ripple | speed, brightness, color, reactive |
| `0x09` | Marquee | speed, brightness |
| `0x0A` | Raindrop | speed, brightness, color |
| `0x0E` | Aurora | speed, brightness, color, reactive |
| `0x11` | Fireworks/Spark | speed, brightness, color, reactive |
| `0x33` | Per-key RGB | brightness (then send LED data) |

#### Color Selection Values

| Value | Color |
|-------|-------|
| `0x00` | None/Off |
| `0x01` | Red |
| `0x02` | Orange |
| `0x03` | Yellow |
| `0x04` | Green |
| `0x05` | Blue |
| `0x06` | Teal/Cyan |
| `0x07` | Purple |
| `0x08` | Random |

#### Direction Values (for Wave effect)

| Value | Direction |
|-------|-----------|
| `0x00` | None |
| `0x01` | Right |
| `0x02` | Left |
| `0x03` | Up |
| `0x04` | Down |

#### Reactive Flag

For effects that support reactive mode (responds to keypresses):
- `0x00` = Non-reactive (continuous animation)
- `0x01` = Reactive (triggers on keypress)

### Command: Set Brightness

Sets the global brightness level (affects all modes).

```
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x09  0x02  BR    0x00  0x00  0x00  0x00  0x00

0x09 = Command ID (SET_BRIGHTNESS)
0x02 = Control code
BR   = Brightness (0-50, where 0=off, 50=maximum)
```

### Command: Get Current Effect

Queries the currently active effect settings.

```
# Send query
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x88  0x00  0x00  0x00  0x00  0x00  0x00  0x00

# Response (8 bytes via GET_REPORT)
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x88  CTRL  EFF   SPD   BR    CLR   DIR   SAVE

CTRL = Control code (0x01=off, 0x02=on)
EFF  = Current effect ID
SPD  = Current speed
BR   = Current brightness
CLR  = Current color
DIR  = Current direction/reactive
SAVE = Saved state
```

To read the response, use a HID GET_REPORT control transfer:
```
bmRequestType: 0xA1 (Device-to-host, Class, Interface)
bRequest:      0x01 (HID GET_REPORT)
wValue:        0x0300 (Feature Report)
wIndex:        0x0001 (Interface 1)
Length:        8 bytes
```

### Command: Get Firmware Version

Queries the keyboard's firmware version.

```
# Send query
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x80  0x00  0x00  0x00  0x00  0x00  0x00  0x00

# Response (8 bytes via GET_REPORT)
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x80  HIGH  LOW   TEST  CUST  0x00  0x00  0x00

Version format: HIGH.LOW.TEST.CUSTOMER
```

### Command: Set Palette Color

Customizes one of the 7 preset colors used by effects.

```
Byte:  [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  0x14  0x00  IDX   RR    GG    BB    0x00  0x00

0x14 = Command ID (SET_PALETTE_COLOR)
IDX  = Color index (1-7, maps to color selection values)
RR   = Red value (0-255)
GG   = Green value (0-255)
BB   = Blue value (0-255)
```

Default palette colors:
| Index | Default Color | RGB |
|-------|--------------|-----|
| 1 | Red | (255, 0, 0) |
| 2 | Orange | (255, 28, 0) |
| 3 | Yellow | (255, 119, 0) |
| 4 | Green | (0, 255, 0) |
| 5 | Blue | (0, 0, 255) |
| 6 | Teal | (0, 255, 255) |
| 7 | Purple | (255, 0, 255) |

### Command: Freeze Animation

To freeze/pause an animation, set its speed to 11:

```
1. Query current effect with GET_EFFECT (0x88)
2. Modify speed value to 11
3. Re-apply with SET_EFFECT (0x08)
```

---

## LED Data Frame Structure

After sending the control commands, LED color data is sent as 8 consecutive interrupt transfers to EP2 OUT.

### Frame Overview

```
Total Frame: 8 rows × 64 bytes = 512 bytes
Each Row:    16 LEDs × 4 bytes = 64 bytes
```

### Single LED Format (4 bytes)

Each LED uses a 4-byte structure:

```
Byte:  [0]      [1]    [2]     [3]
Data:  PADDING  RED    GREEN   BLUE

PADDING: Always 0x00
RED:     0-255 red intensity
GREEN:   0-255 green intensity
BLUE:    0-255 blue intensity
```

### Single Row Format (64 bytes)

Each 64-byte row contains 16 LEDs:

```
Offset:  0  1  2  3    4  5  6  7    8  9 10 11   ...   60 61 62 63
Data:   [LED 0    ]   [LED 1    ]   [LED 2    ]   ...  [LED 15    ]
        00 RR GG BB   00 RR GG BB   00 RR GG BB   ...  00 RR GG BB
```

### Complete Frame (512 bytes)

```
Transfer 1: Row 0, LEDs 0-15  (64 bytes)
Transfer 2: Row 1, LEDs 0-15  (64 bytes)
Transfer 3: Row 2, LEDs 0-15  (64 bytes)
Transfer 4: Row 3, LEDs 0-15  (64 bytes)
Transfer 5: Row 4, LEDs 0-15  (64 bytes)
Transfer 6: Row 5, LEDs 0-15  (64 bytes)
Transfer 7: Row 6, LEDs 0-15  (64 bytes)
Transfer 8: Row 7, LEDs 0-15  (64 bytes)
```

### Byte Offset Calculation

To set the color of LED at position (row, led):

```
base_offset = led × 4
red_offset   = base_offset + 1
green_offset = base_offset + 2
blue_offset  = base_offset + 3

frame[row][red_offset]   = red_value
frame[row][green_offset] = green_value
frame[row][blue_offset]  = blue_value
```

---

## Physical to Data Mapping

**IMPORTANT**: The data structure is **COLUMN-MAJOR**, meaning:

- **Data Row** → Physical keyboard **X coordinate** (column, left to right)
- **LED Index** → Physical keyboard **Y coordinate** (row, top to bottom)

This is the opposite of how you might intuitively expect it!

### Coordinate System

**Physical Keyboard Layout:**
```
        x=0   x=1   x=2   x=3   x=4  ...  x=19
      +-----+-----+-----+-----+-----+    +-----+
y=0   | Esc | F1  | F2  | F3  | F4  |....| End |  ← Function row
      +-----+-----+-----+-----+-----+    +-----+
y=1   |  `  |  1  |  2  |  3  |  4  |....|Num- |  ← Number row
      +-----+-----+-----+-----+-----+    +-----+
y=2   | Tab |  Q  |  W  |  E  |  R  |....|Num+ |  ← QWERTY row
      +-----+-----+-----+-----+-----+    +-----+
y=3   |Caps |  A  |  S  |  D  |  F  |....|Num6 |  ← Home row
      +-----+-----+-----+-----+-----+    +-----+
y=4   |Shift|  \  |  Z  |  X  |  C  |....|NumEn|  ← Shift row
      +-----+-----+-----+-----+-----+    +-----+
y=5   |Ctrl | Fn  | Win |     |Space|....|     |  ← Bottom row
      +-----+-----+-----+-----+-----+    +-----+
y=6   |  ←  |  ↓  |  →  |     |     |    |     |  ← Arrow keys
      +-----+-----+-----+-----+-----+    +-----+
```

### Mapping Pattern

Each **data row** contains LEDs from approximately **2-3 physical columns**. The LEDs within each data row are organized as follows:

```
Data Row 0: Physical columns x=0 to x=1
  - LEDs 0-9:   Column x=0 (Esc, `, Tab, Caps, Shift, Ctrl area)
  - LEDs 10-15: Column x=1 (F1, 1, Q, A, \, Fn area)

Data Row 1: Physical columns x=2 to x=4
  - LEDs 0-5:   Column x=2
  - LEDs 6-11:  Column x=3
  - LEDs 12-15: Column x=4

... and so on
```

### LED Index to Physical Y (Approximate Pattern)

Within each data row segment, the LED indices roughly map to physical rows:

```
LED index mod 6:
  0 → y=1 (number row) or y=5 (bottom row)
  1 → y=0 (function row) or y=4 (shift row)
  2 → y=5 (bottom row) or y=3 (home row)
  3 → y=4 (shift row) or y=2 (QWERTY row)
  4 → y=3 (home row) or y=1 (number row)
  5 → y=2 (QWERTY row) or y=0 (function row)
```

**Note**: This pattern is not perfectly regular. Use the complete mapping table below for accurate key-to-LED correspondence.

---

## Complete Key Mapping Table

This table provides the exact mapping from physical key to data position.

Format: `Key Name` → `(data_row, led_index)` at physical `(x, y)`

### By Physical Column (Data Row)

#### Data Row 0 — Physical Columns x=0 to x=1

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (0, 0) | LCtrl | (0, 5) |
| (0, 2) | CapsLock | (0, 3) |
| (0, 3) | Tab | (0, 2) |
| (0, 4) | ` (backtick) | (0, 1) |
| (0, 5) | Esc | (0, 0) |
| (0, 7) | LShift | (0, 4) |
| (0, 10) | 1 | (1, 1) |
| (0, 11) | F1 | (1, 0) |
| (0, 12) | Fn | (1, 5) |
| (0, 13) | Left \\ | (1, 4) |
| (0, 14) | A | (1, 3) |
| (0, 15) | Q | (1, 2) |

#### Data Row 1 — Physical Columns x=2 to x=4

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (1, 0) | 2 | (2, 1) |
| (1, 1) | F2 | (2, 0) |
| (1, 2) | LWin | (2, 5) |
| (1, 3) | Z | (2, 4) |
| (1, 4) | S | (2, 3) |
| (1, 5) | W | (2, 2) |
| (1, 6) | 3 | (3, 1) |
| (1, 7) | F3 | (3, 0) |
| (1, 8) | LAlt | (3, 5) |
| (1, 9) | X | (3, 4) |
| (1, 10) | D | (3, 3) |
| (1, 11) | E | (3, 2) |
| (1, 12) | 4 | (4, 1) |
| (1, 13) | F4 | (4, 0) |
| (1, 15) | C | (4, 4) |

#### Data Row 2 — Physical Columns x=4 to x=6

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (2, 0) | F | (4, 3) |
| (2, 1) | R | (4, 2) |
| (2, 2) | 5 | (5, 1) |
| (2, 3) | F5 | (5, 0) |
| (2, 5) | V | (5, 4) |
| (2, 6) | G | (5, 3) |
| (2, 7) | T | (5, 2) |
| (2, 8) | 6 | (6, 1) |
| (2, 9) | F6 | (6, 0) |
| (2, 10) | SpaceBar | (4, 5) |
| (2, 11) | B | (6, 4) |
| (2, 12) | H | (6, 3) |
| (2, 13) | Y | (6, 2) |
| (2, 14) | 7 | (7, 1) |
| (2, 15) | F7 | (7, 0) |

#### Data Row 3 — Physical Columns x=7 to x=9

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (3, 1) | N | (7, 4) |
| (3, 2) | J | (7, 3) |
| (3, 3) | U | (7, 2) |
| (3, 4) | 8 | (8, 1) |
| (3, 5) | F8 | (8, 0) |
| (3, 7) | M | (8, 4) |
| (3, 8) | K | (8, 3) |
| (3, 9) | I | (8, 2) |
| (3, 10) | 9 | (9, 1) |
| (3, 11) | F9 | (9, 0) |
| (3, 12) | AltGr | (5, 5) |
| (3, 13) | , (comma) | (9, 4) |
| (3, 14) | L | (9, 3) |
| (3, 15) | O | (9, 2) |

#### Data Row 4 — Physical Columns x=10 to x=12

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (4, 0) | 0 | (10, 1) |
| (4, 1) | F10 | (10, 0) |
| (4, 3) | . (period) | (10, 4) |
| (4, 4) | ; (semicolon) | (10, 3) |
| (4, 5) | P | (10, 2) |
| (4, 6) | - (minus) | (11, 1) |
| (4, 7) | F11 | (11, 0) |
| (4, 8) | RCtrl | (6, 5) |
| (4, 9) | / (slash) | (11, 4) |
| (4, 10) | ' (quote) | (11, 3) |
| (4, 11) | [ | (11, 2) |
| (4, 12) | = (equals) | (12, 1) |
| (4, 13) | F12 | (12, 0) |
| (4, 14) | LeftArrow | (0, 6) |

#### Data Row 5 — Physical Columns x=12 to x=14

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (5, 0) | Right \\ | (12, 3) |
| (5, 1) | ] | (12, 2) |
| (5, 3) | Sc (Screen) | (13, 0) |
| (5, 4) | UpArrow | (7, 5) |
| (5, 5) | RShift | (12, 4) |
| (5, 7) | Enter | (13, 2) |
| (5, 8) | Backspace | (13, 1) |
| (5, 9) | PrtSc | (14, 0) |
| (5, 10) | RightArrow | (2, 6) |
| (5, 11) | Num1 | (13, 4) |
| (5, 12) | Num4 | (13, 3) |
| (5, 13) | Num7 | (14, 2) |
| (5, 14) | NumLock | (14, 1) |
| (5, 15) | Del | (15, 0) |

#### Data Row 6 — Physical Columns x=8 to x=17

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (6, 0) | Num0 | (8, 5) |
| (6, 1) | Num2 | (14, 4) |
| (6, 2) | Num5 | (14, 3) |
| (6, 3) | Num8 | (15, 2) |
| (6, 4) | Num/ | (15, 1) |
| (6, 5) | Home | (16, 0) |
| (6, 6) | Num. | (9, 5) |
| (6, 7) | Num3 | (15, 4) |
| (6, 8) | Num6 | (15, 3) |
| (6, 9) | Num9 | (15, 2) |
| (6, 10) | Num* | (16, 1) |
| (6, 11) | PgUp | (17, 0) |
| (6, 12) | DownArrow | (1, 6) |
| (6, 13) | NumEnter | (16, 4) |
| (6, 15) | Num+ | (17, 2) |

#### Data Row 7 — Physical Columns x=17 to x=19

| Data Position | Key | Physical (x,y) |
|---------------|-----|----------------|
| (7, 0) | Num- | (17, 1) |
| (7, 1) | PgDn | (18, 0) |
| (7, 7) | End | (19, 0) |

---

## Example Implementation

### Pseudocode: Set All Keys to Red

```pseudocode
function setAllKeysRed():
    # Initialize USB device
    device = openUSBDevice(vendorId=0x048d, productId=0x600b)
    detachKernelDriver(device, interface=1)

    # Enable per-key mode (brightness = 50)
    sendControlTransfer(device,
        bmRequestType=0x21, bRequest=0x09,
        wValue=0x0300, wIndex=0x0001,
        data=[0x08, 0x02, 0x33, 0x00, 50, 0x00, 0x00, 0x00])

    # State sync
    sendControlTransfer(device,
        bmRequestType=0x21, bRequest=0x09,
        wValue=0x0300, wIndex=0x0001,
        data=[0x12, 0x00, 0x00, 0x08, 0x00, 0x00, 0x00, 0x00])

    # Build frame data (8 rows × 64 bytes)
    frame = array[8][64] of bytes, initialized to 0

    for row in 0..7:
        for led in 0..15:
            offset = led * 4
            frame[row][offset + 0] = 0x00  # padding
            frame[row][offset + 1] = 0xFF  # red
            frame[row][offset + 2] = 0x00  # green
            frame[row][offset + 3] = 0x00  # blue

    # Send frame via interrupt transfers
    for row in 0..7:
        sendInterruptTransfer(device, endpoint=0x02, data=frame[row])
```

### Pseudocode: Set Specific Key Color

```pseudocode
# Mapping table (partial)
KEY_MAP = {
    "esc":   (0, 5),
    "f1":    (0, 11),
    "a":     (0, 14),
    "space": (2, 10),
    # ... etc
}

function setKeyColor(keyName, red, green, blue):
    if keyName not in KEY_MAP:
        return error("Unknown key")

    (row, led) = KEY_MAP[keyName]

    offset = led * 4
    frame[row][offset + 1] = red
    frame[row][offset + 2] = green
    frame[row][offset + 3] = blue
```

### C Structure Example

```c
#define NUM_ROWS 8
#define NUM_LEDS 16
#define BYTES_PER_LED 4
#define ROW_SIZE (NUM_LEDS * BYTES_PER_LED)  // 64

typedef struct {
    uint8_t padding;  // Always 0
    uint8_t red;
    uint8_t green;
    uint8_t blue;
} __attribute__((packed)) led_color_t;

typedef struct {
    led_color_t leds[NUM_LEDS];
} __attribute__((packed)) led_row_t;

typedef struct {
    led_row_t rows[NUM_ROWS];
} led_frame_t;

// Set a specific LED
void set_led(led_frame_t *frame, int row, int led,
             uint8_t r, uint8_t g, uint8_t b) {
    frame->rows[row].leds[led].padding = 0;
    frame->rows[row].leds[led].red = r;
    frame->rows[row].leds[led].green = g;
    frame->rows[row].leds[led].blue = b;
}
```

---

## Notes and Caveats

1. **Kernel Driver**: On Linux, you may need to detach the kernel HID driver before accessing the device directly.

2. **Permissions**: Raw USB access requires appropriate permissions. Use udev rules (see below) or run as root.

3. **Brightness**: The brightness value in the enable command (0-50) acts as a global multiplier for all LED values.

4. **Gaps in Mapping**: Not all 128 LED positions (8×16) correspond to physical keys. Some positions have no visible effect.

5. **ISO vs ANSI**: This mapping was created on an ISO layout keyboard. ANSI layouts may have slight differences (e.g., the extra backslash key position).

6. **Timing**: No specific delays are required between transfers, but sending commands too rapidly may cause issues on some systems.

---

## Linux udev Rules

To access the keyboard without root privileges, create a udev rule:

```bash
sudo tee /etc/udev/rules.d/99-ite8291.rules << 'EOF'
# ITE 8291 Keyboard RGB Controller
SUBSYSTEM=="usb", ATTR{idVendor}=="048d", ATTR{idProduct}=="600b", MODE="0666"
EOF
```

Then reload the rules:

```bash
sudo udevadm control --reload-rules
sudo udevadm trigger
```

You may need to unplug and replug the keyboard, or reboot for the rules to take effect.

### Alternative: Group-based access

For tighter security, grant access only to a specific group:

```bash
sudo tee /etc/udev/rules.d/99-ite8291.rules << 'EOF'
# ITE 8291 Keyboard RGB Controller
SUBSYSTEM=="usb", ATTR{idVendor}=="048d", ATTR{idProduct}=="600b", MODE="0660", GROUP="plugdev"
EOF
```

Then add your user to the `plugdev` group:

```bash
sudo usermod -aG plugdev $USER
```

Log out and back in for group membership to take effect.

---

## License

This documentation is provided for educational and interoperability purposes. The protocol information was derived through USB packet analysis of the device's communication.
