"""CRC-16-CCITT validation for Wellue ER1 files."""


def crc16_wellue(data: bytes, initial: int = 0xFFFF) -> int:
    """
    Calculate CRC-16-CCITT variant for Wellue ER1 files.

    This implements the CRC algorithm reverse-engineered from the
    AI-ECG Analysis System binary (function at 0x00404F10).

    Args:
        data: Raw file bytes to calculate CRC over
        initial: Initial CRC value (default 0xFFFF)

    Returns:
        16-bit CRC value

    Example:
        >>> crc = crc16_wellue(file_data[:-20])  # Exclude 20-byte footer
    """
    crc = initial

    for byte in data:
        # Rotate CRC left by 8 bits
        crc = ((crc << 8) | (crc >> 8)) & 0xFFFF

        # XOR with data byte
        crc ^= byte

        # XOR with high nibble of low byte shifted right
        crc ^= (crc >> 4) & 0x000F

        # XOR with CRC shifted left by 12
        crc ^= (crc << 12) & 0xFFFF

        # XOR with low byte shifted left by 5
        crc ^= ((crc & 0xFF) << 5) & 0xFFFF

    return crc
