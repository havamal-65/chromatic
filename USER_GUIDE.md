# Chromatic Steganography - User Guide

## Table of Contents

1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Getting Started](#getting-started)
4. [Hiding Messages](#hiding-messages)
5. [Revealing Messages](#revealing-messages)
6. [Understanding Key Files](#understanding-key-files)
7. [Best Practices](#best-practices)
8. [Troubleshooting](#troubleshooting)
9. [Technical Details](#technical-details)

---

## Introduction

Chromatic is a desktop steganography application that allows you to hide encrypted messages inside ordinary images. The hidden messages are:

- **Invisible**: The output image looks identical to the original
- **Encrypted**: Protected by military-grade ChaCha20 encryption
- **Secure**: Requires a key file to decrypt and reveal the message

### How It Works

1. Your message is converted to a numeric format
2. It's encrypted using a key derived from any file you choose
3. The encrypted data is hidden in the least significant bits of the image pixels
4. The result is a normal-looking PNG image that contains your secret message

---

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)

### Install Dependencies

```bash
# Navigate to the chromatic directory
cd chromatic

# Install required packages
pip install -r requirements.txt
```

### Verify Installation

```bash
# Run the application
python -m src.main
```

If the GUI window opens, you're ready to go!

---

## Getting Started

### Launching the Application

```bash
python -m src.main
```

The application has two main tabs:
- **Hide Message**: Embed a secret message in an image
- **Reveal Message**: Extract a hidden message from an image

---

## Hiding Messages

### Step-by-Step Guide

1. **Select a Cover Image**
   - Click "Select Cover Image" or drag and drop an image
   - Supported formats: PNG, JPG, JPEG, BMP, TIFF, WebP
   - Larger images can hide longer messages
   - The application will display the image capacity

2. **Choose a Key File**
   - Click "Select Key File"
   - This can be **any file** (image, document, audio, etc.)
   - **Important**: Keep this file safe! You'll need it to reveal the message
   - The same key file must be used for both hiding and revealing

3. **Enter Your Message**
   - Type or paste your message in the text area
   - Multi-line messages are fully supported
   - The character counter shows how much space you're using
   - **Supported characters**:
     - Letters: A-Z (converted to uppercase)
     - Digits: 0-9
     - Punctuation: `. , ! ? ' " - : ; ( ) @ # $ % & + = /`
     - Whitespace: space, newline, tab

4. **Save the Stego Image**
   - Click "HIDE MESSAGE"
   - Choose where to save the output PNG file
   - The process may take a few seconds for large images

### Example Capacity

| Image Size | Approximate Capacity |
|------------|---------------------|
| 640 × 480 | ~115,000 characters |
| 1280 × 720 | ~345,000 characters |
| 1920 × 1080 | ~777,000 characters |

### Tips for Hiding

- Use photos rather than simple graphics (better statistical hiding)
- Don't reuse the same cover image multiple times
- Keep the message within the capacity shown
- Choose a unique key file with good randomness

---

## Revealing Messages

### Step-by-Step Guide

1. **Select the Stego Image**
   - Click "Select Stego Image" or drag and drop
   - This must be a PNG image that contains a hidden message
   - **Important**: The image must not have been modified or compressed

2. **Choose the Key File**
   - Click "Select Key File"
   - This must be the **exact same file** used when hiding the message
   - Even a single byte difference will result in garbage output

3. **Reveal the Message**
   - Click "REVEAL MESSAGE"
   - The hidden message will appear in the text area
   - If successful, you'll see a confirmation message

4. **Save or Copy the Message**
   - Click "Copy to Clipboard" to copy the message
   - Click "Save as File" to save it as a text file

### What If It Fails?

If you see an error or garbage text, possible reasons:

- Wrong key file
- Image doesn't contain a hidden message
- Image has been modified (e.g., re-saved, compressed)
- Image is corrupted

---

## Understanding Key Files

### What Is a Key File?

A key file is any file you choose to use as the encryption key. The application:

1. Reads the entire file
2. Computes a SHA-256 hash (fingerprint) of the contents
3. Uses this hash as the encryption key

### Choosing a Good Key File

**Good choices:**
- Large photos or images (more randomness)
- Binary files (executables, archives)
- Audio or video files
- Documents with unique content

**Avoid:**
- Empty files (will cause an error)
- Very small files (less secure)
- Common files that others might have

### Security Considerations

- **Never lose your key file!** Without it, the message cannot be revealed
- **Store it securely** - anyone with the key file can reveal your messages
- **Don't use the same key file for sensitive, unrelated messages**
- **Consider using a large, unique file** for better security

---

## Best Practices

### For Maximum Security

1. **Use unique cover images**: Don't hide multiple messages in copies of the same image
2. **Choose random-looking key files**: Photos with lots of detail are good choices
3. **Delete the original cover image** after creating the stego image
4. **Use large images**: More capacity = better statistical hiding
5. **Don't modify stego images**: Any editing will destroy the hidden message

### For Reliability

1. **Always save as PNG**: The application outputs PNG for lossless storage
2. **Don't compress stego images**: JPEG compression will destroy the hidden data
3. **Test your workflow**: Try hiding and revealing a test message first
4. **Keep backups of key files**: Store them separately from stego images

### For Convenience

1. **Organize your files**: Keep cover images, key files, and outputs in separate folders
2. **Use descriptive filenames**: But don't reveal what's hidden (e.g., "vacation_photo.png" not "secret_message.png")
3. **Document which key goes with which image** (in a secure location)

---

## Troubleshooting

### "Message too long for this image"

**Problem**: Your message exceeds the image capacity.

**Solutions**:
- Shorten your message
- Use a larger cover image
- Compress your message before encoding (manually)

### "Unsupported character at position X"

**Problem**: Your message contains a character that's not supported.

**Solutions**:
- Remove or replace the unsupported character
- Check the list of supported characters above
- Common issues: tabs, newlines, special Unicode characters

### "Key file is empty or unreadable"

**Problem**: The key file is empty or can't be read.

**Solutions**:
- Make sure the file exists and is not empty
- Check file permissions
- Try a different key file

### "Decryption failed: wrong key file or corrupted image"

**Problem**: Unable to reveal the message.

**Solutions**:
- Verify you're using the correct key file
- Check that the stego image hasn't been modified
- Make sure the image actually contains a hidden message
- Verify the image is in PNG format

### Application Won't Start

**Problem**: GUI doesn't appear when running the application.

**Solutions**:
```bash
# Check if dependencies are installed
pip install -r requirements.txt

# Try running with Python directly
python src/main.py

# Check for error messages in the terminal
```

---

## Technical Details

### Encryption

- **Algorithm**: ChaCha20 stream cipher
- **Key size**: 256 bits (32 bytes)
- **Nonce size**: 128 bits (16 bytes)
- **Key derivation**: SHA-256 hash of key file

### Steganography

- **Method**: LSB (Least Significant Bit) embedding
- **Embedding rate**: 1 bit per color channel (3 bits per pixel)
- **Output format**: PNG (lossless compression)
- **EXIF handling**: Original EXIF data is preserved

### Data Layout

Hidden data structure in the image:

| Bytes | Content |
|-------|---------|
| 0-15 | Random nonce (16 bytes) |
| 16-19 | Message length (4 bytes, big-endian) |
| 20+ | Encrypted message with terminator |
| Remainder | Random padding |

### Character Encoding

| Range | Characters |
|-------|------------|
| 0-25 | A-Z |
| 26-35 | 0-9 |
| 36-55 | `. , ! ? ' " - : ; ( ) @ # $ % & + = /` and space |
| 56 | Newline (`\n`) |
| 57 | Tab (`\t`) |
| 58-254 | Reserved for future use |
| 255 | Message terminator |

### Limitations

- **Case sensitivity**: All letters are converted to uppercase
- **Character set**: Limited to the supported characters listed above
- **File format**: Output must be PNG (input can be various formats)
- **Capacity**: Limited by image size (see capacity table)

---

## FAQ

**Q: Can I hide images or files, not just text?**
A: Currently, only text messages are supported. Binary files would need to be encoded (e.g., base64) first.

**Q: Is this cryptographically secure?**
A: The encryption (ChaCha20) is secure, but LSB steganography can be detected by statistical analysis. This protects against casual inspection, not determined forensic analysis.

**Q: Can I use a password instead of a key file?**
A: Not currently. The application requires a file. You could create a text file with your password, but this is less secure than using a large, random file.

**Q: What happens if I lose my key file?**
A: The message cannot be recovered. The encryption is designed to be unbreakable without the key.

**Q: Can I hide multiple messages in one image?**
A: No. Each stego image contains one message.

**Q: Will the stego image be the same file size as the original?**
A: Approximately, yes. The LSB changes don't significantly affect file size, though PNG compression may vary slightly.

---

## Support

For issues, bug reports, or feature requests, please check:

- The troubleshooting section above
- The README.md file in the project directory
- The source code documentation

---

## Security Warning

**This application is for educational and privacy purposes. Remember:**

- Steganography provides security through obscurity
- LSB embedding can be detected by specialized tools
- Always use strong, unique key files
- Don't rely on this for life-or-death secrets
- Be aware of legal restrictions on encryption in your jurisdiction

---

## License

This software is provided as-is for educational purposes. See LICENSE file for details.
