"""
Character encoding and decoding module.

Converts text to numeric values using the Chromatic character table:
- 0-25: A-Z
- 26-35: 0-9
- 36-57: Punctuation, special characters, newline, tab
- 255: TERMINATOR
"""

from typing import List, Tuple


# Character mapping table
CHAR_TABLE = {
    # Letters A-Z (0-25)
    'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7,
    'I': 8, 'J': 9, 'K': 10, 'L': 11, 'M': 12, 'N': 13, 'O': 14, 'P': 15,
    'Q': 16, 'R': 17, 'S': 18, 'T': 19, 'U': 20, 'V': 21, 'W': 22, 'X': 23,
    'Y': 24, 'Z': 25,

    # Digits 0-9 (26-35)
    '0': 26, '1': 27, '2': 28, '3': 29, '4': 30,
    '5': 31, '6': 32, '7': 33, '8': 34, '9': 35,

    # Special characters (36-57)
    ' ': 36,   # space
    '.': 37,   # period
    ',': 38,   # comma
    '!': 39,   # exclamation
    '?': 40,   # question
    "'": 41,   # apostrophe
    '"': 42,   # quote
    '-': 43,   # hyphen
    ':': 44,   # colon
    ';': 45,   # semicolon
    '(': 46,   # left paren
    ')': 47,   # right paren
    '@': 48,   # at sign
    '#': 49,   # hash
    '$': 50,   # dollar
    '%': 51,   # percent
    '&': 52,   # ampersand
    '+': 53,   # plus
    '=': 54,   # equals
    '/': 55,   # slash
    '\n': 56,  # newline
    '\t': 57,  # tab
}

# Reverse mapping for decoding
NUM_TABLE = {v: k for k, v in CHAR_TABLE.items()}

# Terminator byte
TERMINATOR = 255


def validate(plaintext: str) -> Tuple[bool, List[str]]:
    """
    Validate that all characters in plaintext are supported.

    Args:
        plaintext: Text to validate

    Returns:
        Tuple of (is_valid, list_of_errors)
    """
    errors = []

    for i, char in enumerate(plaintext):
        upper_char = char.upper()
        if upper_char not in CHAR_TABLE:
            errors.append(f"Unsupported character at position {i}: '{char}' (code: {ord(char)})")

    return (len(errors) == 0, errors)


def encode(plaintext: str) -> bytes:
    """
    Convert plaintext string to bytes using character table.

    Args:
        plaintext: Text to encode (will be converted to uppercase)

    Returns:
        Encoded message as bytes with terminator

    Raises:
        ValueError: If plaintext contains unsupported characters
    """
    # Validate input
    is_valid, errors = validate(plaintext)
    if not is_valid:
        raise ValueError(f"Invalid characters in message:\n" + "\n".join(errors))

    # Convert to uppercase and encode
    encoded = []
    for char in plaintext.upper():
        encoded.append(CHAR_TABLE[char])

    # Add terminator
    encoded.append(TERMINATOR)

    return bytes(encoded)


def decode(data: bytes) -> str:
    """
    Convert encoded bytes back to plaintext string.

    Args:
        data: Encoded message bytes

    Returns:
        Decoded plaintext string (uppercase)

    Raises:
        ValueError: If data contains invalid byte values
    """
    result = []

    for i, byte_val in enumerate(data):
        if byte_val == TERMINATOR:
            # Stop at terminator
            break

        if byte_val not in NUM_TABLE:
            raise ValueError(f"Invalid byte value at position {i}: {byte_val}")

        result.append(NUM_TABLE[byte_val])

    return ''.join(result)


def get_supported_chars() -> str:
    """
    Get a string of all supported characters.

    Returns:
        String containing all supported characters
    """
    # Sort by value to get them in order
    sorted_chars = sorted(CHAR_TABLE.items(), key=lambda x: x[1])
    return ''.join(char for char, _ in sorted_chars)


def calculate_encoded_size(plaintext: str) -> int:
    """
    Calculate the size in bytes after encoding (including terminator).

    Args:
        plaintext: Text to encode

    Returns:
        Number of bytes required
    """
    return len(plaintext) + 1  # +1 for terminator
