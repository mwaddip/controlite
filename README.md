# Controlite

Linux RGB keyboard controller for ITE 8291 keyboards (USB ID `048d:600b`).

## Features

- Per-key RGB color control
- Built-in effects (rainbow, wave, breathing, etc.)
- Interactive key mapping tool
- Comprehensive protocol documentation

## Requirements

```bash
pip install pyusb
```

## Usage

### Set all keys to a color

```bash
sudo python3 keyleds.py fill red
sudo python3 keyleds.py fill "#ff5500"
```

### Set specific keys

```bash
sudo python3 keyleds.py key wasd red
sudo python3 keyleds.py key esc,f1,f2 blue
```

### Built-in effects

```bash
sudo python3 keyleds.py effect rainbow
sudo python3 keyleds.py effect breathing
sudo python3 keyleds.py effect wave
```

### Turn off

```bash
sudo python3 keyleds.py off
```

### List available keys and effects

```bash
python3 keyleds.py list
```

## Key Mapping Tool

If your keyboard has a different layout or you need to remap keys:

```bash
sudo python3 keymapper.py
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
