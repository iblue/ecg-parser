"""Main parser for Wellue ER1-LW ECG files."""

import struct
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np

from ecg_parser.parser.crc16 import crc16_wellue
from ecg_parser.parser.decoder import DifferentialDecoder
from ecg_parser.parser.exceptions import (
    CRCValidationError,
    FileFormatError,
    FooterValidationError,
    HeaderValidationError,
)


@dataclass
class ER1Recording:
    """Parsed ER1-LW recording data."""

    samples: np.ndarray
    sample_rate: int
    duration_seconds: int
    filename: str
    recording_datetime: Optional[datetime] = None

    @property
    def duration_computed(self) -> float:
        """Duration computed from sample count."""
        return len(self.samples) / self.sample_rate

    def to_millivolts(self) -> np.ndarray:
        """
        Convert raw samples to millivolts.

        Resolution: 2.56 µV/count (1 mV = 390.625 counts)
        """
        return self.samples.astype(np.float64) * 2.56 / 1000.0


class ER1Reader:
    """
    Parser for Wellue ER1-LW ECG files.

    File structure:
        - Header: 10 bytes (version 0x01 0x02 + 8 reserved bytes)
        - Data: Variable length differential encoded samples
        - Zero padding: Variable
        - Footer: 20 bytes (duration, CRC-16, reserved, magic)

    Usage:
        >>> reader = ER1Reader()
        >>> recording = reader.read(Path("R20251220153158"))
        >>> print(f"Duration: {recording.duration_seconds} seconds")
        >>> print(f"Samples: {len(recording.samples)}")
    """

    HEADER_SIZE = 10
    FOOTER_SIZE = 20
    HEADER_MAGIC = b"\x01\x02"
    FOOTER_MAGIC = b"\x38\x04\x5a\xa5"
    SAMPLE_RATE = 125

    def __init__(self, verify_crc: bool = True):
        """
        Initialize ER1 reader.

        Args:
            verify_crc: Whether to validate CRC-16 checksum (default True)
        """
        self.verify_crc = verify_crc

    def read(self, filepath: Path) -> ER1Recording:
        """
        Read and parse an ER1-LW file.

        Args:
            filepath: Path to the ECG file

        Returns:
            ER1Recording with decoded samples and metadata

        Raises:
            HeaderValidationError: If header magic bytes are invalid
            FooterValidationError: If footer magic bytes are invalid
            CRCValidationError: If CRC checksum doesn't match
            FileFormatError: If file structure is invalid
        """
        filepath = Path(filepath)
        data = filepath.read_bytes()

        # Validate minimum size
        if len(data) < self.HEADER_SIZE + self.FOOTER_SIZE:
            raise FileFormatError(
                f"File too small: {len(data)} bytes "
                f"(minimum {self.HEADER_SIZE + self.FOOTER_SIZE})"
            )

        # Validate structure
        self._validate_header(data)
        self._validate_footer(data)

        if self.verify_crc:
            self._validate_crc(data)

        # Parse metadata from footer
        duration = struct.unpack("<I", data[-20:-16])[0]

        # Parse recording datetime from filename (format: R<YYYYMMDDHHMMSS>)
        recording_datetime = self._parse_filename_datetime(filepath.name)

        # Find end of data (before zero padding)
        data_end = self._find_data_end(data)

        # Decode samples
        decoder = DifferentialDecoder()
        samples = decoder.decode(data, self.HEADER_SIZE, data_end)

        return ER1Recording(
            samples=np.array(samples, dtype=np.int16),
            sample_rate=self.SAMPLE_RATE,
            duration_seconds=duration,
            filename=filepath.name,
            recording_datetime=recording_datetime,
        )

    def _validate_header(self, data: bytes) -> None:
        """Validate header magic bytes."""
        if data[0:2] != self.HEADER_MAGIC:
            raise HeaderValidationError(
                f"Invalid header: expected {self.HEADER_MAGIC.hex()}, "
                f"got {data[0:2].hex()}"
            )

        # Check first data byte is sync marker
        if data[self.HEADER_SIZE] != 0x80:
            raise HeaderValidationError(
                f"Missing initial sync marker at offset {self.HEADER_SIZE}"
            )

    def _validate_footer(self, data: bytes) -> None:
        """Validate footer magic bytes."""
        if data[-4:] != self.FOOTER_MAGIC:
            raise FooterValidationError(
                f"Invalid footer magic: expected {self.FOOTER_MAGIC.hex()}, "
                f"got {data[-4:].hex()}"
            )

    def _validate_crc(self, data: bytes) -> None:
        """Validate CRC-16 checksum."""
        stored_crc = struct.unpack("<H", data[-16:-14])[0]
        calculated_crc = crc16_wellue(data[:-20])

        if stored_crc != calculated_crc:
            raise CRCValidationError(stored_crc, calculated_crc)

    def _find_data_end(self, data: bytes) -> int:
        """Find end of data section (before zero padding and footer)."""
        # Start from end of file minus footer, scan backwards past zeros
        data_end = len(data) - self.FOOTER_SIZE - 1

        while data_end >= self.HEADER_SIZE and data[data_end] == 0:
            data_end -= 1

        return data_end + 1  # Include the last non-zero byte

    def _parse_filename_datetime(self, filename: str) -> Optional[datetime]:
        """Parse recording datetime from filename pattern R<YYYYMMDDHHMMSS>."""
        if not filename.startswith("R") or len(filename) < 15:
            return None

        try:
            timestamp_str = filename[1:15]  # Extract YYYYMMDDHHMMSS
            return datetime.strptime(timestamp_str, "%Y%m%d%H%M%S")
        except ValueError:
            return None

    def validate_file(self, filepath: Path) -> tuple[bool, str]:
        """
        Validate file structure without fully parsing.

        Args:
            filepath: Path to the ECG file

        Returns:
            Tuple of (is_valid, message)
        """
        try:
            filepath = Path(filepath)
            data = filepath.read_bytes()

            if len(data) < self.HEADER_SIZE + self.FOOTER_SIZE:
                return False, "File too small"

            self._validate_header(data)
            self._validate_footer(data)

            if self.verify_crc:
                self._validate_crc(data)

            return True, "Valid"

        except HeaderValidationError as e:
            return False, f"Header error: {e}"
        except FooterValidationError as e:
            return False, f"Footer error: {e}"
        except CRCValidationError as e:
            return False, f"CRC error: {e}"
        except Exception as e:
            return False, f"Error: {e}"
