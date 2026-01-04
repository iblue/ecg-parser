# ECG Parser

A Python library for parsing Wellue ER1-LW ECG/Holter monitor recordings.

## Features

- Parse binary ER1-LW files to extract ECG signal data
- CRC-16 validation for data integrity
- Convert raw ADC values to millivolts
- Export to JSON format
- Command-line interface

## Installation

```bash
pip install .
```

For development:

```bash
pip install -e ".[dev]"
```

## Usage

### Command Line

Extract ECG data to JSON:

```bash
ecg-parse extract R20251220153158 -o output.json
```

Display file information:

```bash
ecg-parse info R20251220153158
```

Validate file integrity:

```bash
ecg-parse validate R20251220153158
```

### Python API

```python
from ecg_parser import ER1Reader

reader = ER1Reader()
recording = reader.read("R20251220153158")

print(f"Duration: {recording.duration_seconds} seconds")
print(f"Sample rate: {recording.sample_rate} Hz")
print(f"Total samples: {len(recording.samples)}")

# Convert to millivolts
mv_signal = recording.to_millivolts()
```

## File Format

See [FILE_FORMAT.md](FILE_FORMAT.md) for details on the ER1-LW binary file structure.

## Requirements

- Python 3.10+
- numpy
- typer
- rich

## License

MIT
