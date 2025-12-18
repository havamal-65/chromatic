"""
Image processing module for LSB steganography.

Handles loading, saving, embedding, and extracting hidden data in images.
"""

import struct
from pathlib import Path
from typing import Optional, Tuple
import secrets

from PIL import Image
import piexif
import numpy as np


# Header structure: 16 bytes nonce + 4 bytes length
HEADER_SIZE = 20
NONCE_SIZE = 16
LENGTH_SIZE = 4


class ImageData:
    """Container for image data and metadata."""

    def __init__(self, image: Image.Image, exif_data: Optional[bytes] = None):
        """
        Initialize ImageData.

        Args:
            image: PIL Image object
            exif_data: Optional EXIF data bytes
        """
        self.image = image
        self.exif_data = exif_data
        self.width = image.width
        self.height = image.height


def load_image(file_path: str) -> ImageData:
    """
    Load an image from file.

    Args:
        file_path: Path to image file

    Returns:
        ImageData object

    Raises:
        FileNotFoundError: If image file doesn't exist
        ValueError: If file is not a valid image
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {file_path}")

    try:
        image = Image.open(file_path)

        # Convert to RGB if necessary (handles RGBA, L, etc.)
        if image.mode != 'RGB':
            image = image.convert('RGB')

        # Extract EXIF data if present
        exif_data = None
        if 'exif' in image.info:
            exif_data = image.info['exif']

        return ImageData(image, exif_data)

    except Exception as e:
        raise ValueError(f"Failed to load image: {e}")


def get_capacity(image_data: ImageData) -> int:
    """
    Calculate the maximum number of message bytes that can be hidden.

    Args:
        image_data: ImageData object

    Returns:
        Maximum message size in bytes (excluding header and terminator)
    """
    # Total bits available (3 bits per pixel: R, G, B)
    total_bits = image_data.width * image_data.height * 3

    # Convert to bytes
    total_bytes = total_bits // 8

    # Subtract header (nonce + length) and terminator
    usable_bytes = total_bytes - HEADER_SIZE - 1

    return max(0, usable_bytes)


def _embed_byte(pixels: np.ndarray, byte_val: int, bit_offset: int) -> int:
    """
    Embed a single byte into the LSBs of the pixel array.

    Args:
        pixels: Flattened numpy array of pixel values
        byte_val: Byte value to embed (0-255)
        bit_offset: Starting bit position in the pixel array

    Returns:
        New bit offset after embedding
    """
    for bit_pos in range(8):
        # Extract bit from byte (MSB first)
        bit = (byte_val >> (7 - bit_pos)) & 1

        # bit_offset directly indexes into flattened pixel array
        if bit_offset >= len(pixels):
            raise ValueError("Insufficient image capacity")

        # Embed bit in LSB
        pixels[bit_offset] = (pixels[bit_offset] & 0xFE) | bit

        bit_offset += 1

    return bit_offset


def _extract_byte(pixels: np.ndarray, bit_offset: int) -> Tuple[int, int]:
    """
    Extract a single byte from the LSBs of the pixel array.

    Args:
        pixels: Flattened numpy array of pixel values
        bit_offset: Starting bit position in the pixel array

    Returns:
        Tuple of (extracted_byte, new_bit_offset)
    """
    byte_val = 0

    for bit_pos in range(8):
        # bit_offset directly indexes into flattened pixel array
        if bit_offset >= len(pixels):
            raise ValueError("Unexpected end of image data")

        # Extract LSB
        bit = pixels[bit_offset] & 1

        # Build byte (MSB first)
        byte_val = (byte_val << 1) | bit

        bit_offset += 1

    return byte_val, bit_offset


def embed(image_data: ImageData, data: bytes) -> ImageData:
    """
    Embed data into image using LSB steganography.

    Data format:
    - Bytes 0-15: Nonce (16 bytes)
    - Bytes 16-19: Message length (4 bytes, big-endian uint32)
    - Bytes 20+: Encrypted message with terminator
    - Remaining: Random padding

    Args:
        image_data: Source ImageData object
        data: Data to embed (nonce + length + encrypted message)

    Returns:
        New ImageData object with embedded data

    Raises:
        ValueError: If data is too large for image capacity
    """
    # Check capacity
    capacity = get_capacity(image_data)
    if len(data) - HEADER_SIZE > capacity:
        raise ValueError(
            f"Data too large: {len(data) - HEADER_SIZE} bytes, "
            f"image capacity is {capacity} bytes"
        )

    # Create a copy of the image
    img_copy = image_data.image.copy()

    # Convert to numpy array for faster processing
    img_array = np.array(img_copy)
    original_shape = img_array.shape

    # Flatten to 1D array of all color values
    pixels = img_array.flatten()

    # Embed data
    bit_offset = 0
    for byte_val in data:
        bit_offset = _embed_byte(pixels, byte_val, bit_offset)

    # Fill remaining space with random padding
    total_capacity_bytes = (image_data.width * image_data.height * 3) // 8
    remaining_bytes = total_capacity_bytes - len(data)

    if remaining_bytes > 0:
        padding = secrets.token_bytes(remaining_bytes)
        for byte_val in padding:
            try:
                bit_offset = _embed_byte(pixels, byte_val, bit_offset)
            except ValueError:
                # Reached end of image
                break

    # Reshape back to original image shape
    img_array = pixels.reshape(original_shape)

    # Convert back to PIL Image
    result_image = Image.fromarray(img_array.astype('uint8'), 'RGB')

    return ImageData(result_image, image_data.exif_data)


def extract(image_data: ImageData, length: int) -> bytes:
    """
    Extract hidden data from image using LSB steganography.

    Args:
        image_data: ImageData object containing hidden data
        length: Number of bytes to extract

    Returns:
        Extracted data bytes

    Raises:
        ValueError: If requested length exceeds image capacity
    """
    # Check capacity
    total_capacity = (image_data.width * image_data.height * 3) // 8
    if length > total_capacity:
        raise ValueError(
            f"Requested {length} bytes, but image capacity is only {total_capacity} bytes"
        )

    # Convert to numpy array
    img_array = np.array(image_data.image)

    # Flatten to 1D array of all color values
    pixels = img_array.flatten()

    # Extract data
    extracted = []
    bit_offset = 0

    for _ in range(length):
        byte_val, bit_offset = _extract_byte(pixels, bit_offset)
        extracted.append(byte_val)

    return bytes(extracted)


def save_image(image_data: ImageData, file_path: str, preserve_exif: bool = True):
    """
    Save image to file, optionally preserving EXIF data.

    Args:
        image_data: ImageData object to save
        file_path: Output file path (should end in .png)
        preserve_exif: Whether to preserve original EXIF data

    Raises:
        ValueError: If save operation fails
    """
    try:
        # Prepare save parameters
        save_kwargs = {
            'format': 'PNG',
            'optimize': False,  # Don't optimize to preserve exact LSBs
        }

        # Add EXIF data if available and requested
        if preserve_exif and image_data.exif_data:
            save_kwargs['exif'] = image_data.exif_data

        # Save image
        image_data.image.save(file_path, **save_kwargs)

    except Exception as e:
        raise ValueError(f"Failed to save image: {e}")


def create_stego_image(cover_image_path: str, nonce: bytes, encrypted_message: bytes,
                       output_path: str) -> ImageData:
    """
    High-level function to create a steganographic image.

    Args:
        cover_image_path: Path to cover image
        nonce: 16-byte nonce
        encrypted_message: Encrypted message bytes (includes terminator)
        output_path: Where to save the stego image

    Returns:
        ImageData object of the created stego image

    Raises:
        ValueError: If operation fails
    """
    # Load cover image
    cover = load_image(cover_image_path)

    # Build data to embed: nonce + length + encrypted_message
    message_length = len(encrypted_message)
    length_bytes = struct.pack('>I', message_length)  # Big-endian uint32

    data = nonce + length_bytes + encrypted_message

    # Embed data
    stego = embed(cover, data)

    # Save stego image
    save_image(stego, output_path, preserve_exif=True)

    return stego


def extract_from_stego_image(stego_image_path: str) -> Tuple[bytes, bytes]:
    """
    High-level function to extract hidden data from a steganographic image.

    Args:
        stego_image_path: Path to stego image

    Returns:
        Tuple of (nonce, encrypted_message)

    Raises:
        ValueError: If extraction fails
    """
    # Load stego image
    stego = load_image(stego_image_path)

    # Extract header first (nonce + length)
    header = extract(stego, HEADER_SIZE)

    # Parse header
    nonce = header[:NONCE_SIZE]
    message_length = struct.unpack('>I', header[NONCE_SIZE:HEADER_SIZE])[0]

    # Validate message length
    capacity = get_capacity(stego)
    if message_length > capacity + HEADER_SIZE:
        raise ValueError(
            f"Invalid message length {message_length}: exceeds image capacity"
        )

    # Extract encrypted message
    # Re-extract everything: header + message
    total_length = HEADER_SIZE + message_length
    all_data = extract(stego, total_length)

    encrypted_message = all_data[HEADER_SIZE:]

    return nonce, encrypted_message
