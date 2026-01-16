# Controlite

Linux RGB keyboard controller for ITE 8291 keyboards (USB ID `048d:600b`).

## Features

- Per-key RGB color control
- Built-in effects (rainbow, wave, breathing, etc.)
- Interactive key mapping tool
- Comprehensive protocol documentation

## Installation

### 1. Install dependencies

```bash
pip install pyusb
```

### 2. Set up udev rules (Linux)

To use without root, create a udev rule:

```bash
sudo tee /etc/udev/rules.d/99-ite8291.rules << 'EOF'
# ITE 8291 Keyboard RGB Controller
SUBSYSTEM=="usb", ATTR{idVendor}=="048d", ATTR{idProduct}=="600b", MODE="0666"
EOF

sudo udevadm control --reload-rules
sudo udevadm trigger
```

You may need to unplug and replug your keyboard, or reboot.

## Usage

### Set all keys to a color

```bash
python3 keyleds.py fill red
python3 keyleds.py fill "#ff5500"
```

### Set specific keys

```bash
python3 keyleds.py key wasd red
python3 keyleds.py key esc,f1,f2 blue
```

### Built-in effects

```bash
python3 keyleds.py effect rainbow
python3 keyleds.py effect breathing
python3 keyleds.py effect wave
```

### Turn off

```bash
python3 keyleds.py off
```

### List available keys and effects

```bash
python3 keyleds.py list
```

## Key Mapping Tool

If your keyboard has a different layout or you need to remap keys:

```bash
python3 keymapper.py
```

This lights each LED individually and lets you record which physical key it corresponds to.

## Documentation

See [ITE8291_PROTOCOL.md](ITE8291_PROTOCOL.md) for complete protocol documentation, including:

- USB communication details
- Control command formats
- LED data frame structure
- Physical-to-data coordinate mapping
- Complete key mapping table

## Supported Keyboards

- ITE 8291 Rev 0.03 (USB `048d:600b`)

Other ITE 8291 variants (`048d:6004`, `048d:6006`, `048d:ce00`) may work with modifications.

## License

MIT
