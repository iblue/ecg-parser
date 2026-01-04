"""Custom exceptions for ECG parser."""


class ECGParserError(Exception):
    """Base exception for ECG parser."""

    pass


class FileFormatError(ECGParserError):
    """Invalid file format."""

    pass


class HeaderValidationError(FileFormatError):
    """Invalid header magic bytes."""

    pass


class FooterValidationError(FileFormatError):
    """Invalid footer magic bytes."""

    pass


class CRCValidationError(FileFormatError):
    """CRC checksum mismatch."""

    def __init__(self, expected: int, calculated: int):
        self.expected = expected
        self.calculated = calculated
        super().__init__(
            f"CRC mismatch: expected 0x{expected:04X}, got 0x{calculated:04X}"
        )


class DecodingError(ECGParserError):
    """Error during differential decoding."""

    pass
