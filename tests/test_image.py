"""
Unit tests for the image processing module.
"""

import pytest
import tempfile
import secrets
from pathlib import Path
from PIL import Image
import numpy as np

from src import image


def create_test_image(width=100, height=100, color=(128, 128, 128)):
    """Create a test image."""
    img = Image.new('RGB', (width, height), color)
    return img


def save_test_image(img, suffix='.png'):
    """Save test image to temporary file."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as f:
        img.save(f.name)
        return f.name


class TestLoadImage:
    """Tests for loading images."""

    def test_load_png_image(self):
        """Test loading PNG image."""
        img = create_test_image(100, 100)
        img_path = save_test_image(img, '.png')

        try:
            img_data = image.load_image(img_path)
            assert img_data.width == 100
            assert img_data.height == 100
            assert img_data.image.mode == 'RGB'
        finally:
            Path(img_path).unlink()

    def test_load_jpg_image(self):
        """Test loading JPEG image."""
        img = create_test_image(100, 100)
        img_path = save_test_image(img, '.jpg')

        try:
            img_data = image.load_image(img_path)
            assert img_data.width == 100
            assert img_data.height == 100
            assert img_data.image.mode == 'RGB'
        finally:
            Path(img_path).unlink()

    def test_load_converts_to_rgb(self):
        """Test that non-RGB images are converted to RGB."""
        img = Image.new('L', (100, 100), 128)  # Grayscale
        img_path = save_test_image(img, '.png')

        try:
            img_data = image.load_image(img_path)
            assert img_data.image.mode == 'RGB'
        finally:
            Path(img_path).unlink()

    def test_load_nonexistent_file(self):
        """Test that nonexistent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            image.load_image("/nonexistent/image.png")

    def test_load_invalid_image(self):
        """Test that invalid image file raises ValueError."""
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            f.write(b"not an image")
            f.flush()
            img_path = f.name

        try:
            with pytest.raises(ValueError):
                image.load_image(img_path)
        finally:
            Path(img_path).unlink()


class TestGetCapacity:
    """Tests for capacity calculation."""

    def test_capacity_small_image(self):
        """Test capacity of small image."""
        img = create_test_image(10, 10)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            capacity = image.get_capacity(img_data)

            # 10x10 = 100 pixels
            # 100 pixels * 3 channels = 300 bits
            # 300 bits / 8 = 37.5 -> 37 bytes total
            # 37 - 20 (header) - 1 (terminator) = 20 bytes
            expected = (10 * 10 * 3 // 8) - 20 - 1
            assert capacity == expected
        finally:
            Path(img_path).unlink()

    def test_capacity_medium_image(self):
        """Test capacity of medium image."""
        img = create_test_image(640, 480)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            capacity = image.get_capacity(img_data)

            # 640x480 = 307,200 pixels
            # 307,200 * 3 = 921,600 bits
            # 921,600 / 8 = 115,200 bytes
            # 115,200 - 20 - 1 = 115,183 bytes
            expected = (640 * 480 * 3 // 8) - 20 - 1
            assert capacity == expected
            assert capacity > 115000  # Should be around 115,183
        finally:
            Path(img_path).unlink()

    def test_capacity_large_image(self):
        """Test capacity of large image."""
        img = create_test_image(1920, 1080)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            capacity = image.get_capacity(img_data)

            expected = (1920 * 1080 * 3 // 8) - 20 - 1
            assert capacity == expected
            assert capacity > 777000  # Should be around 777,583
        finally:
            Path(img_path).unlink()


class TestEmbedExtract:
    """Tests for embedding and extracting data."""

    def test_embed_small_data(self):
        """Test embedding small amount of data."""
        img = create_test_image(100, 100)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            nonce = secrets.token_bytes(16)
            message = b"Hello!"
            length_bytes = len(message).to_bytes(4, 'big')
            data = nonce + length_bytes + message

            result = image.embed(img_data, data)

            assert result.width == img_data.width
            assert result.height == img_data.height
            assert result.image.mode == 'RGB'
        finally:
            Path(img_path).unlink()

    def test_embed_too_much_data(self):
        """Test that embedding too much data raises ValueError."""
        img = create_test_image(10, 10)  # Very small image
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            capacity = image.get_capacity(img_data)

            # Try to embed more data than capacity
            nonce = secrets.token_bytes(16)
            message = b"X" * (capacity + 100)  # Exceeds capacity
            length_bytes = len(message).to_bytes(4, 'big')
            data = nonce + length_bytes + message

            with pytest.raises(ValueError) as exc_info:
                image.embed(img_data, data)
            assert "too large" in str(exc_info.value).lower()
        finally:
            Path(img_path).unlink()

    def test_extract_data(self):
        """Test extracting data from image."""
        img = create_test_image(100, 100)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            nonce = secrets.token_bytes(16)
            message = b"Hello, World!"
            length_bytes = len(message).to_bytes(4, 'big')
            data = nonce + length_bytes + message

            # Embed data
            stego = image.embed(img_data, data)

            # Extract data
            extracted = image.extract(stego, len(data))

            assert extracted == data
        finally:
            Path(img_path).unlink()

    def test_extract_too_much_data(self):
        """Test that extracting too much data raises ValueError."""
        img = create_test_image(10, 10)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)
            total_capacity = (img_data.width * img_data.height * 3) // 8

            with pytest.raises(ValueError):
                image.extract(img_data, total_capacity + 100)
        finally:
            Path(img_path).unlink()

    def test_embed_extract_roundtrip(self):
        """Test full embed/extract round trip."""
        img = create_test_image(200, 200)
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)

            # Create test data
            nonce = secrets.token_bytes(16)
            message = b"The quick brown fox jumps over the lazy dog!"
            length_bytes = len(message).to_bytes(4, 'big')
            original_data = nonce + length_bytes + message

            # Embed
            stego = image.embed(img_data, original_data)

            # Extract
            extracted_data = image.extract(stego, len(original_data))

            assert extracted_data == original_data
        finally:
            Path(img_path).unlink()

    def test_embed_preserves_visual_similarity(self):
        """Test that embedding doesn't significantly alter image visually."""
        img = create_test_image(100, 100, (128, 128, 128))
        img_path = save_test_image(img)

        try:
            img_data = image.load_image(img_path)

            nonce = secrets.token_bytes(16)
            message = b"Secret message!"
            length_bytes = len(message).to_bytes(4, 'big')
            data = nonce + length_bytes + message

            stego = image.embed(img_data, data)

            # Convert to numpy arrays
            original_array = np.array(img_data.image)
            stego_array = np.array(stego.image)

            # Calculate maximum difference
            max_diff = np.abs(original_array.astype(int) - stego_array.astype(int)).max()

            # LSB changes should only change values by at most 1
            assert max_diff <= 1
        finally:
            Path(img_path).unlink()


class TestSaveImage:
    """Tests for saving images."""

    def test_save_png(self):
        """Test saving image as PNG."""
        img = create_test_image(100, 100)
        img_data = image.ImageData(img)

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            output_path = f.name

        try:
            image.save_image(img_data, output_path)

            # Verify file exists and is valid
            assert Path(output_path).exists()
            loaded = Image.open(output_path)
            assert loaded.size == (100, 100)
        finally:
            Path(output_path).unlink()

    def test_save_preserves_exif(self):
        """Test that EXIF data is preserved when requested."""
        # Create image with EXIF data
        img = create_test_image(100, 100)

        # Note: This is a simplified test. In practice, EXIF handling
        # with Pillow can be complex. This tests the basic functionality.
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            output_path = f.name

        try:
            img_data = image.ImageData(img, exif_data=b"fake_exif_data")
            image.save_image(img_data, output_path, preserve_exif=True)

            assert Path(output_path).exists()
        finally:
            Path(output_path).unlink()


class TestHighLevelFunctions:
    """Tests for high-level convenience functions."""

    def test_create_stego_image(self):
        """Test creating steganographic image."""
        # Create cover image
        cover_img = create_test_image(200, 200)
        cover_path = save_test_image(cover_img)

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            output_path = f.name

        try:
            nonce = secrets.token_bytes(16)
            encrypted_message = b"Encrypted secret message!"

            result = image.create_stego_image(
                cover_path,
                nonce,
                encrypted_message,
                output_path
            )

            # Verify output exists
            assert Path(output_path).exists()

            # Verify it's a valid image
            loaded = Image.open(output_path)
            assert loaded.size == (200, 200)
        finally:
            Path(cover_path).unlink()
            Path(output_path).unlink(missing_ok=True)

    def test_extract_from_stego_image(self):
        """Test extracting from steganographic image."""
        # Create cover image
        cover_img = create_test_image(200, 200)
        cover_path = save_test_image(cover_img)

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Create stego image
            original_nonce = secrets.token_bytes(16)
            original_message = b"Secret message to extract!"

            image.create_stego_image(
                cover_path,
                original_nonce,
                original_message,
                stego_path
            )

            # Extract from stego image
            extracted_nonce, extracted_message = image.extract_from_stego_image(stego_path)

            assert extracted_nonce == original_nonce
            assert extracted_message == original_message
        finally:
            Path(cover_path).unlink()
            Path(stego_path).unlink(missing_ok=True)

    def test_full_stego_roundtrip(self):
        """Test full steganographic round trip."""
        cover_img = create_test_image(300, 300)
        cover_path = save_test_image(cover_img)

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Original data
            original_nonce = secrets.token_bytes(16)
            original_message = b"THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG 1234567890!"

            # Create stego image
            image.create_stego_image(
                cover_path,
                original_nonce,
                original_message,
                stego_path
            )

            # Extract from stego image
            extracted_nonce, extracted_message = image.extract_from_stego_image(stego_path)

            # Verify
            assert extracted_nonce == original_nonce
            assert extracted_message == original_message
        finally:
            Path(cover_path).unlink()
            Path(stego_path).unlink(missing_ok=True)
