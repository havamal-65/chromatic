# Chromatic Steganography Application

A desktop application that hides encrypted messages inside ordinary images using steganography.

## Features

- **LSB Steganography**: Embeds data in the least significant bits of image pixels
- **ChaCha20 Encryption**: Military-grade encryption for message security
- **File-based Keys**: Use any file as an encryption key
- **EXIF Preservation**: Maintains original image metadata
- **User-friendly GUI**: Drag-and-drop interface for easy operation

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### GUI Mode

```bash
python -m src.main
```

### Clean Text (Remove Unsupported Characters)

If you're copying text from PDFs or Word documents, use the text cleaner to remove Unicode characters:

```bash
# Clean a file
python -m src.text_cleaner input.txt output.txt

# Or pipe text
python -m src.text_cleaner < input.txt > output.txt
```

This replaces en-dashes (–), curly quotes (' "), and other Unicode characters with ASCII equivalents.

### Hide a Message

1. Select a cover image (PNG, JPG, BMP, etc.)
2. Choose a key file (any file)
3. Enter your message
4. Save the output PNG image

### Reveal a Message

1. Select the stego image (PNG with hidden message)
2. Choose the same key file used for encryption
3. Click "Reveal Message" to extract the hidden text

## Security

- Uses ChaCha20 stream cipher with 256-bit keys
- Key derived from SHA-256 hash of key file
- Unique nonce for each encryption operation
- No visible changes to cover image

## Character Support

Supports uppercase letters (A-Z), digits (0-9), common punctuation, newlines, and tabs:
- Letters: `A-Z`
- Digits: `0-9`
- Punctuation: `. , ! ? ' " - : ; ( ) @ # $ % & + = /`
- Whitespace: space, newline (`\n`), tab (`\t`)

All letters are converted to uppercase during encoding. Multi-line messages are fully supported.

**Automatic Cleaning:** The GUI automatically cleans pasted text, converting Unicode characters (en-dashes, curly quotes, etc.) to supported ASCII equivalents. Just paste and go!

## Capacity

The maximum message length depends on image size:
- 640×480 image: ~115,000 characters
- 1920×1080 image: ~777,000 characters

## Testing

```bash
pytest tests/
```

## Technical Details

- **Embedding Method**: LSB (1 bit per color channel)
- **Encryption**: ChaCha20
- **Key Derivation**: SHA-256
- **Output Format**: PNG (lossless)
- **Header**: 16-byte nonce + 4-byte message length

## License

MIT License
