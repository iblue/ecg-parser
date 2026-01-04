"""Differential encoding state machine decoder for ER1-LW ECG data."""

from typing import List


class DifferentialDecoder:
    """
    State machine decoder for ER1 differential encoding.

    The ER1-LW uses 8-bit signed differential encoding where each byte
    represents the change from the previous sample value.

    State machine:
        - State 0: Normal decode mode (check for escape sequences)
        - State 1: Read baseline low byte (after 0x80)
        - State 2: Read baseline high byte, compute and output baseline
        - State 3: Extended positive delta (after 0x7F): delta = byte + 127
        - State 4: Extended negative delta (after 0x81): delta = -(byte + 127)

    Escape sequences (only recognized in state 0):
        - 0x80: Sync/Baseline reset - next 2 bytes are 16-bit baseline value
        - 0x7F: Extended positive delta - next byte + 127 gives delta (+127 to +382)
        - 0x81: Extended negative delta - -(next byte + 127) gives delta (-127 to -382)
    """

    SYNC_MARKER = 0x80
    EXTENDED_POS = 0x7F
    EXTENDED_NEG = 0x81

    def __init__(self):
        self.reset()

    def reset(self):
        """Reset decoder state."""
        self.state = 0
        self.previous = 0
        self.low_byte = 0

    def decode(self, data: bytes, start_offset: int, end_offset: int) -> List[int]:
        """
        Decode differential-encoded ECG data.

        Args:
            data: Raw file bytes
            start_offset: Byte offset to start decoding
            end_offset: Byte offset to stop decoding (exclusive)

        Returns:
            List of 16-bit signed sample values
        """
        samples = []
        i = start_offset

        while i < end_offset:
            byte = data[i]
            i += 1

            if self.state == 0:  # Normal decode mode
                if byte == self.SYNC_MARKER:
                    self.state = 1  # Read baseline low byte
                elif byte == self.EXTENDED_POS:
                    self.state = 3  # Extended positive delta
                elif byte == self.EXTENDED_NEG:
                    self.state = 4  # Extended negative delta
                else:
                    # Regular signed 8-bit delta
                    delta = byte if byte < 128 else byte - 256
                    self.previous = self._clamp16(self.previous + delta)
                    samples.append(self.previous)

            elif self.state == 1:  # Baseline low byte
                self.low_byte = byte  # Zero-extended
                self.state = 2

            elif self.state == 2:  # Baseline high byte
                high_byte = byte if byte < 128 else byte - 256  # Sign-extended
                self.previous = self.low_byte + (high_byte * 256)
                samples.append(self.previous)
                self.state = 0

            elif self.state == 3:  # Extended positive delta
                delta = byte + 127
                self.previous = self._clamp16(self.previous + delta)
                samples.append(self.previous)
                self.state = 0

            elif self.state == 4:  # Extended negative delta
                delta = -(byte + 127)
                self.previous = self._clamp16(self.previous + delta)
                samples.append(self.previous)
                self.state = 0

        return samples

    @staticmethod
    def _clamp16(value: int) -> int:
        """Clamp to signed 16-bit range with wrap-around."""
        if value > 32767:
            return value - 65536
        elif value < -32768:
            return value + 65536
        return value
