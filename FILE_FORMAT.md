# Wellue ER1-LW ECG File Format Documentation

This document describes the file format used by the Wellue ER1-LW ECG device.

## Overview

The ER1-LW device stores ECG recordings in a proprietary binary format with:
- 8-bit differential encoding for efficient compression
- Escape sequences for extended delta ranges (beyond -128 to +127)
- Periodic baseline sync markers for drift correction
- CRC validation with magic number footer

## File Naming Convention

Files are named with pattern: `R<YYYYMMDDHHMMSS>` (no extension)
- Example: `R20251220153158` = Recording from Dec 20, 2025, 15:31:58

## File Structure

```
+------------------+
|     Header       |  (10 bytes, fixed)
+------------------+
|                  |
|   ECG Data       |  (Variable length, differential encoded)
|                  |
+------------------+
|   Zero Padding   |  (Variable, pad to alignment)
+------------------+
|     Footer       |  (20 bytes)
+------------------+
```

## Header Format (10 bytes)

| Offset | Size | Description |
|--------|------|-------------|
| 0x00 | 2 | File version: `0x01 0x02` |
| 0x02 | 6 | Reserved (zeros) |
| 0x08 | 2 | Unknown field (observed: `0x09 0x00`) |

**Data stream begins immediately at offset 0x0A (byte 10).**

The first three bytes of the data stream are always:
- `0x80` - Sync marker (baseline reset)
- Low byte of initial 16-bit baseline value
- High byte of initial 16-bit baseline value (signed)

## Footer Format (20 bytes)

The footer is located at the end of the file, preceded by variable-length zero padding:

| Offset from EOF | Size | Description |
|-----------------|------|-------------|
| -20 | 4 | Duration in seconds (little-endian 32-bit) |
| -16 | 2 | CRC-16 checksum (little-endian) |
| -14 | 2 | Reserved (zeros) |
| -12 | 8 | Reserved (zeros) |
| -4 | 4 | Magic: `0x38 0x04 0x5A 0xA5` |

**Note:** The data section is followed by variable-length zero padding before the footer. Decoders should stop when encountering the zero padding region.

## CRC-16 Algorithm

The CRC is calculated over all bytes from the start of the file up to (but not including) the 20-byte footer. This includes the header, ECG data, and zero padding.

**Algorithm:** CRC-16-CCITT variant with the following per-byte operations:
1. Rotate CRC left by 8 bits
2. XOR with data byte
3. XOR with high nibble of low byte shifted right by 4
4. XOR with CRC shifted left by 12
5. XOR with low byte shifted left by 5

**Parameters:**
- Initial value: 0xFFFF
- Polynomial: 0x1021 (CRC-16-CCITT)
- Input range: Bytes 0 to (file_size - 21) inclusive

## Data Encoding

### Differential Encoding

The data uses 8-bit signed differential encoding where each byte represents the change from the previous sample value:

```
sample[n] = sample[n-1] + delta
```

Where `delta` is a signed 8-bit value (-128 to +127).

### Escape Sequences

Three special byte values trigger escape sequences:

| Byte | Meaning | Description |
|------|---------|-------------|
| `0x80` | Sync/Baseline Reset | Read new 16-bit baseline value |
| `0x7F` | Extended Positive Delta | Next byte: `delta = byte + 127` |
| `0x81` | Extended Negative Delta | Next byte: `delta = -(byte + 127)` |

**Important:** These escape codes are ONLY recognized in normal decode mode. When reading escape sequence data bytes, all byte values 0x00-0xFF are treated as data.

### Baseline Reset (0x80 Sync Marker)

After encountering `0x80`:
1. Read low byte of 16-bit baseline (zero-extended)
2. Read high byte of 16-bit baseline (sign-extended), compute:
   ```
   baseline = low_byte + (sign_extend(high_byte) * 256)
   ```
3. Return to normal delta processing

Sync markers appear periodically (typically every 15-60 seconds) to correct baseline drift and provide recovery points.

### Extended Delta Calculation

**After `0x7F` (positive overflow):**
```
extended_delta = next_byte + 127
sample[n] = sample[n-1] + extended_delta
```
Range: +127 to +382

**After `0x81` (negative overflow):**
```
extended_delta = -(next_byte + 127)
sample[n] = sample[n-1] + extended_delta
```
Range: -127 to -382

This allows deltas in the range of approximately -382 to +382 using 2-byte sequences.

## Signal Parameters

- **Sample Rate**: 125 Hz
- **Resolution**: 16-bit signed samples (typically ranging -4000 to +32767)
- **Recording Length**: Supports multi-hour Holter recordings (5+ hours observed)

## Voltage Conversion

The raw 16-bit sample values require conversion to millivolts for clinical interpretation.

- **Resolution: 2.56 µV/count** (1 LSB = 2.56 µV)
- **1 mV = 390.625 counts**

## Validation

To validate a file:

1. Check header starts with `0x01 0x02`
2. Check footer ends with `0x38 0x04 0x5A 0xA5`
3. Verify first data byte (offset 0x0A) is `0x80`
4. Verify CRC-16: Calculate CRC over bytes 0 to (file_size - 21), compare with stored value at offset -16

## Multi-Channel Mode

The format supports multi-channel recording (up to 8 channels), though the ER1-LW device uses single-channel mode. In multi-channel mode:

- Channel count is configured externally (not stored in file header)
- `0x80` sync marker initiates baseline reset for all channels
- Following bytes provide baseline values for each channel in sequence
- Regular deltas are applied round-robin to each channel

## Notes

- The device is also sold as ER1-LB (likely Bluetooth vs WiFi variant)
- The format supports cardiac event detection for various arrhythmias
