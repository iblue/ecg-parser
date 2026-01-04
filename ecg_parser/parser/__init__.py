"""ECG file parsing modules."""

from ecg_parser.parser.er1_reader import ER1Reader, ER1Recording
from ecg_parser.parser.decoder import DifferentialDecoder
from ecg_parser.parser.crc16 import crc16_wellue
from ecg_parser.parser.exceptions import (
    ECGParserError,
    FileFormatError,
    HeaderValidationError,
    FooterValidationError,
    CRCValidationError,
    DecodingError,
)

__all__ = [
    "ER1Reader",
    "ER1Recording",
    "DifferentialDecoder",
    "crc16_wellue",
    "ECGParserError",
    "FileFormatError",
    "HeaderValidationError",
    "FooterValidationError",
    "CRCValidationError",
    "DecodingError",
]
