"""
Text cleaning utility for Chromatic Steganography.

Cleans text to use only supported ASCII characters by replacing
common Unicode characters with ASCII equivalents.
"""

import sys
import unicodedata


def clean_text(text: str) -> str:
    """
    Clean text to use only Chromatic-supported characters.

    Replaces common Unicode characters with ASCII equivalents:
    - En-dashes (–) → hyphens (-)
    - Em-dashes (—) → hyphens (-)
    - Curly quotes (' ' " ") → straight quotes (' ")
    - Other smart punctuation → ASCII equivalents
    - Removes unsupported characters

    Args:
        text: Text to clean

    Returns:
        Cleaned text with only supported characters
    """
    # Replace common Unicode punctuation
    replacements = {
        # Dashes
        '–': '-',  # en-dash
        '—': '-',  # em-dash
        '−': '-',  # minus sign

        # Quotes
        ''': "'",  # left single quote
        ''': "'",  # right single quote
        '"': '"',  # left double quote
        '"': '"',  # right double quote
        '„': '"',  # double low-9 quote

        # Ellipsis
        '…': '...',

        # Spaces
        '\xa0': ' ',  # non-breaking space
        '\u2003': ' ',  # em space
        '\u2002': ' ',  # en space

        # Special characters that might appear
        '￾': '',  # replacement character (remove)
        '\ufeff': '',  # zero-width no-break space (remove)
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Normalize Unicode to decomposed form and remove combining characters
    text = unicodedata.normalize('NFKD', text)

    # Additional ASCII replacements for common markdown/formatting characters
    ascii_replacements = {
        '`': "'",  # backtick to quote
        '*': '',   # asterisk (used for bold/italic) - remove
        '_': '',   # underscore (used for italic) - remove
        '[': '(',  # square brackets to parens
        ']': ')',
        '{': '(',  # curly braces to parens
        '}': ')',
        '<': '(',  # angle brackets to parens
        '>': ')',
        '|': '/',  # pipe to slash
        '\\': '/', # backslash to slash
        '^': '',   # caret - remove
        '~': '-',  # tilde to hyphen
    }

    for old, new in ascii_replacements.items():
        text = text.replace(old, new)

    # Filter to only supported characters
    # This is the definitive list from encoding.py
    supported_chars = set('ABCDEFGHIJKLMNOPQRSTUVWXYZ'
                         'abcdefghijklmnopqrstuvwxyz'
                         '0123456789'
                         ' .,:;!?\'"()-@#$%&+=/\n\t')

    cleaned = ''.join(c for c in text if c in supported_chars)

    return cleaned


def main():
    """Command-line interface for text cleaning."""
    if len(sys.argv) > 1:
        # Read from file
        input_file = sys.argv[1]
        with open(input_file, 'r', encoding='utf-8') as f:
            text = f.read()

        cleaned = clean_text(text)

        # Output to stdout or file
        if len(sys.argv) > 2:
            output_file = sys.argv[2]
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(cleaned)
            print(f"Cleaned text saved to: {output_file}")
        else:
            print(cleaned)
    else:
        # Interactive mode
        print("Chromatic Text Cleaner")
        print("=" * 50)
        print("Paste your text (press Ctrl+D or Ctrl+Z when done):")
        print()

        lines = []
        try:
            while True:
                line = input()
                lines.append(line)
        except EOFError:
            pass

        text = '\n'.join(lines)
        cleaned = clean_text(text)

        print("\n" + "=" * 50)
        print("CLEANED TEXT:")
        print("=" * 50)
        print(cleaned)


if __name__ == '__main__':
    main()
