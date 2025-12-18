"""
Unit tests for the encoding module.
"""

import pytest
from src import encoding


class TestValidation:
    """Tests for character validation."""

    def test_valid_uppercase_letters(self):
        """Test that uppercase letters are valid."""
        is_valid, errors = encoding.validate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        assert is_valid
        assert len(errors) == 0

    def test_valid_lowercase_letters(self):
        """Test that lowercase letters are valid (converted to uppercase)."""
        is_valid, errors = encoding.validate("abcdefghijklmnopqrstuvwxyz")
        assert is_valid
        assert len(errors) == 0

    def test_valid_digits(self):
        """Test that digits are valid."""
        is_valid, errors = encoding.validate("0123456789")
        assert is_valid
        assert len(errors) == 0

    def test_valid_punctuation(self):
        """Test that supported punctuation is valid."""
        is_valid, errors = encoding.validate(" .,'!?\"\":;()@#$%&+=/")
        assert is_valid
        assert len(errors) == 0

    def test_valid_newline_and_tab(self):
        """Test that newlines and tabs are valid."""
        is_valid, errors = encoding.validate("HELLO\nWORLD\tTEST")
        assert is_valid
        assert len(errors) == 0

    def test_invalid_character(self):
        """Test that invalid characters are detected."""
        is_valid, errors = encoding.validate("ABC~123")
        assert not is_valid
        assert len(errors) == 1
        assert "position 3" in errors[0]
        assert "~" in errors[0]

    def test_multiple_invalid_characters(self):
        """Test detection of multiple invalid characters."""
        is_valid, errors = encoding.validate("ABC~DEF[GHI]")
        assert not is_valid
        assert len(errors) == 3

    def test_empty_string(self):
        """Test that empty string is valid."""
        is_valid, errors = encoding.validate("")
        assert is_valid
        assert len(errors) == 0


class TestEncoding:
    """Tests for encoding text to bytes."""

    def test_encode_uppercase_letters(self):
        """Test encoding uppercase letters."""
        result = encoding.encode("ABC")
        assert result == bytes([0, 1, 2, 255])  # A=0, B=1, C=2, TERM=255

    def test_encode_lowercase_converted(self):
        """Test that lowercase letters are converted to uppercase."""
        result = encoding.encode("abc")
        assert result == bytes([0, 1, 2, 255])  # Same as "ABC"

    def test_encode_digits(self):
        """Test encoding digits."""
        result = encoding.encode("012")
        assert result == bytes([26, 27, 28, 255])  # 0=26, 1=27, 2=28

    def test_encode_space(self):
        """Test encoding space."""
        result = encoding.encode("A B")
        assert result == bytes([0, 36, 1, 255])  # A, space, B

    def test_encode_punctuation(self):
        """Test encoding punctuation."""
        result = encoding.encode(".")
        assert result == bytes([37, 255])  # period=37

    def test_encode_newline(self):
        """Test encoding newline."""
        result = encoding.encode("A\nB")
        assert result == bytes([0, 56, 1, 255])  # A, newline, B

    def test_encode_tab(self):
        """Test encoding tab."""
        result = encoding.encode("A\tB")
        assert result == bytes([0, 57, 1, 255])  # A, tab, B

    def test_encode_mixed_content(self):
        """Test encoding mixed content."""
        result = encoding.encode("HELLO WORLD!")
        expected = [
            7, 4, 11, 11, 14,  # HELLO
            36,  # space
            22, 14, 17, 11, 3,  # WORLD
            39,  # !
            255  # terminator
        ]
        assert result == bytes(expected)

    def test_encode_empty_string(self):
        """Test encoding empty string."""
        result = encoding.encode("")
        assert result == bytes([255])  # Just terminator

    def test_encode_invalid_character_raises(self):
        """Test that invalid characters raise ValueError."""
        with pytest.raises(ValueError) as exc_info:
            encoding.encode("ABC~DEF")
        assert "Invalid characters" in str(exc_info.value)
        assert "~" in str(exc_info.value)


class TestDecoding:
    """Tests for decoding bytes to text."""

    def test_decode_uppercase_letters(self):
        """Test decoding uppercase letters."""
        data = bytes([0, 1, 2, 255])
        result = encoding.decode(data)
        assert result == "ABC"

    def test_decode_digits(self):
        """Test decoding digits."""
        data = bytes([26, 27, 28, 255])
        result = encoding.decode(data)
        assert result == "012"

    def test_decode_mixed_content(self):
        """Test decoding mixed content."""
        data = bytes([7, 4, 11, 11, 14, 36, 22, 14, 17, 11, 3, 39, 255])
        result = encoding.decode(data)
        assert result == "HELLO WORLD!"

    def test_decode_with_newline(self):
        """Test decoding with newline."""
        data = bytes([0, 56, 1, 255])
        result = encoding.decode(data)
        assert result == "A\nB"

    def test_decode_with_tab(self):
        """Test decoding with tab."""
        data = bytes([0, 57, 1, 255])
        result = encoding.decode(data)
        assert result == "A\tB"

    def test_decode_stops_at_terminator(self):
        """Test that decoding stops at terminator."""
        data = bytes([0, 1, 2, 255, 3, 4, 5])
        result = encoding.decode(data)
        assert result == "ABC"  # Should not include DEF after terminator

    def test_decode_no_terminator(self):
        """Test decoding without terminator."""
        data = bytes([0, 1, 2])
        result = encoding.decode(data)
        assert result == "ABC"

    def test_decode_empty_data(self):
        """Test decoding empty data."""
        data = bytes([255])
        result = encoding.decode(data)
        assert result == ""

    def test_decode_invalid_byte_raises(self):
        """Test that invalid byte values raise ValueError."""
        data = bytes([0, 1, 100, 255])  # 100 is reserved/invalid
        with pytest.raises(ValueError) as exc_info:
            encoding.decode(data)
        assert "Invalid byte value" in str(exc_info.value)


class TestRoundTrip:
    """Tests for encoding/decoding round trips."""

    def test_roundtrip_simple(self):
        """Test round trip with simple text."""
        original = "HELLO"
        encoded = encoding.encode(original)
        decoded = encoding.decode(encoded)
        assert decoded == original

    def test_roundtrip_complex(self):
        """Test round trip with complex text."""
        original = "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG 1234567890!"
        encoded = encoding.encode(original)
        decoded = encoding.decode(encoded)
        assert decoded == original

    def test_roundtrip_case_normalized(self):
        """Test that round trip normalizes case to uppercase."""
        original_lower = "hello world"
        encoded = encoding.encode(original_lower)
        decoded = encoding.decode(encoded)
        assert decoded == "HELLO WORLD"

    def test_roundtrip_all_supported_chars(self):
        """Test round trip with all supported characters."""
        supported = encoding.get_supported_chars()
        encoded = encoding.encode(supported)
        decoded = encoding.decode(encoded)
        assert decoded == supported.upper()


class TestUtilityFunctions:
    """Tests for utility functions."""

    def test_get_supported_chars(self):
        """Test getting supported characters."""
        supported = encoding.get_supported_chars()
        assert "A" in supported
        assert "Z" in supported
        assert "0" in supported
        assert "9" in supported
        assert " " in supported
        assert "." in supported

    def test_calculate_encoded_size(self):
        """Test calculating encoded size."""
        assert encoding.calculate_encoded_size("") == 1  # Just terminator
        assert encoding.calculate_encoded_size("A") == 2  # A + terminator
        assert encoding.calculate_encoded_size("HELLO") == 6  # 5 chars + terminator

    def test_calculate_encoded_size_matches_actual(self):
        """Test that calculated size matches actual encoding."""
        text = "HELLO WORLD"
        calculated = encoding.calculate_encoded_size(text)
        actual = len(encoding.encode(text))
        assert calculated == actual
