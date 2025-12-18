"""
Integration tests for the complete steganography workflow.
"""

import pytest
import tempfile
from pathlib import Path
from PIL import Image

from src import encoding, crypto, image


def create_test_image(width=640, height=480):
    """Create a test image."""
    img = Image.new('RGB', (width, height), (100, 150, 200))
    return img


class TestEndToEndWorkflow:
    """Test complete end-to-end workflows."""

    def test_hide_and_reveal_simple_message(self):
        """Test hiding and revealing a simple message."""
        # Setup
        cover_img = create_test_image()
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            cover_img.save(f.name)
            cover_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"my secret key file content")
            f.flush()
            key_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Hide message
            original_message = "HELLO WORLD!"

            # Encode
            encoded = encoding.encode(original_message)

            # Encrypt
            encrypted = crypto.encrypt_with_key_file(encoded, key_path)

            # Embed in image
            image.create_stego_image(
                cover_path,
                encrypted['nonce'],
                encrypted['ciphertext'],
                stego_path
            )

            # Reveal message
            # Extract from image
            extracted_nonce, extracted_ciphertext = image.extract_from_stego_image(stego_path)

            # Decrypt
            decrypted = crypto.decrypt_with_key_file(
                extracted_nonce,
                extracted_ciphertext,
                key_path
            )

            # Decode
            revealed_message = encoding.decode(decrypted)

            # Verify
            assert revealed_message == original_message

        finally:
            Path(cover_path).unlink()
            Path(key_path).unlink()
            Path(stego_path).unlink(missing_ok=True)

    def test_hide_and_reveal_long_message(self):
        """Test hiding and revealing a long message."""
        cover_img = create_test_image(800, 600)
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            cover_img.save(f.name)
            cover_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.bin') as f:
            f.write(b"x" * 1000)  # Larger key file
            f.flush()
            key_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Create a long message
            original_message = "THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG. " * 100

            # Full workflow
            encoded = encoding.encode(original_message)
            encrypted = crypto.encrypt_with_key_file(encoded, key_path)
            image.create_stego_image(
                cover_path,
                encrypted['nonce'],
                encrypted['ciphertext'],
                stego_path
            )

            # Extract and verify
            extracted_nonce, extracted_ciphertext = image.extract_from_stego_image(stego_path)
            decrypted = crypto.decrypt_with_key_file(
                extracted_nonce,
                extracted_ciphertext,
                key_path
            )
            revealed_message = encoding.decode(decrypted)

            assert revealed_message == original_message.upper()

        finally:
            Path(cover_path).unlink()
            Path(key_path).unlink()
            Path(stego_path).unlink(missing_ok=True)

    def test_wrong_key_produces_garbage(self):
        """Test that using wrong key file produces garbage, not the original message."""
        cover_img = create_test_image()
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            cover_img.save(f.name)
            cover_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"correct key")
            f.flush()
            correct_key_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"wrong key")
            f.flush()
            wrong_key_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Hide with correct key
            original_message = "SECRET MESSAGE"
            encoded = encoding.encode(original_message)
            encrypted = crypto.encrypt_with_key_file(encoded, correct_key_path)
            image.create_stego_image(
                cover_path,
                encrypted['nonce'],
                encrypted['ciphertext'],
                stego_path
            )

            # Try to reveal with wrong key
            extracted_nonce, extracted_ciphertext = image.extract_from_stego_image(stego_path)
            decrypted = crypto.decrypt_with_key_file(
                extracted_nonce,
                extracted_ciphertext,
                wrong_key_path
            )

            # Decoding should fail or produce garbage
            # (ChaCha20 will decrypt to garbage bytes)
            try:
                revealed = encoding.decode(decrypted)
                # If it doesn't raise an error, it should at least not match
                assert revealed != original_message
            except ValueError:
                # Expected: decoding garbage bytes should fail
                pass

        finally:
            Path(cover_path).unlink()
            Path(correct_key_path).unlink()
            Path(wrong_key_path).unlink()
            Path(stego_path).unlink(missing_ok=True)

    def test_different_key_files_produce_different_results(self):
        """Test that different key files produce different encrypted results."""
        cover_img = create_test_image()
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            cover_img.save(f.name)
            cover_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"key file 1")
            f.flush()
            key_path_1 = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"key file 2")
            f.flush()
            key_path_2 = f.name

        try:
            message = "SAME MESSAGE"
            encoded = encoding.encode(message)

            # Encrypt with first key
            encrypted_1 = crypto.encrypt_with_key_file(encoded, key_path_1)

            # Encrypt with second key
            encrypted_2 = crypto.encrypt_with_key_file(encoded, key_path_2)

            # Ciphertexts should be different
            assert encrypted_1['ciphertext'] != encrypted_2['ciphertext']

        finally:
            Path(cover_path).unlink()
            Path(key_path_1).unlink()
            Path(key_path_2).unlink()

    def test_message_at_capacity_limit(self):
        """Test hiding message at capacity limit."""
        # Create small image
        cover_img = create_test_image(100, 100)
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            cover_img.save(f.name)
            cover_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"key")
            f.flush()
            key_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Calculate maximum message size
            img_data = image.load_image(cover_path)
            capacity = image.get_capacity(img_data)

            # Create message at capacity (accounting for terminator)
            # Capacity is for encrypted message + terminator
            # We need to work backwards from encrypted size
            # For simplicity, use a message that's slightly under capacity
            message = "A" * (capacity - 20)  # Leave some room for safety

            # Full workflow
            encoded = encoding.encode(message)
            encrypted = crypto.encrypt_with_key_file(encoded, key_path)

            # Should succeed
            image.create_stego_image(
                cover_path,
                encrypted['nonce'],
                encrypted['ciphertext'],
                stego_path
            )

            # Verify extraction works
            extracted_nonce, extracted_ciphertext = image.extract_from_stego_image(stego_path)
            decrypted = crypto.decrypt_with_key_file(
                extracted_nonce,
                extracted_ciphertext,
                key_path
            )
            revealed = encoding.decode(decrypted)

            assert revealed == message.upper()

        finally:
            Path(cover_path).unlink()
            Path(key_path).unlink()
            Path(stego_path).unlink(missing_ok=True)

    def test_various_image_formats_as_cover(self):
        """Test using various image formats as cover images."""
        formats = ['.png', '.jpg', '.bmp']

        for fmt in formats:
            cover_img = create_test_image(200, 200)
            with tempfile.NamedTemporaryFile(delete=False, suffix=fmt) as f:
                cover_img.save(f.name)
                cover_path = f.name

            with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
                f.write(b"key")
                f.flush()
                key_path = f.name

            with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
                stego_path = f.name

            try:
                message = f"TEST MESSAGE FOR {fmt} FORMAT"
                encoded = encoding.encode(message)
                encrypted = crypto.encrypt_with_key_file(encoded, key_path)

                # Should work with any input format
                image.create_stego_image(
                    cover_path,
                    encrypted['nonce'],
                    encrypted['ciphertext'],
                    stego_path
                )

                # Verify
                extracted_nonce, extracted_ciphertext = image.extract_from_stego_image(stego_path)
                decrypted = crypto.decrypt_with_key_file(
                    extracted_nonce,
                    extracted_ciphertext,
                    key_path
                )
                revealed = encoding.decode(decrypted)

                assert revealed == message.upper()

            finally:
                Path(cover_path).unlink()
                Path(key_path).unlink()
                Path(stego_path).unlink(missing_ok=True)

    def test_special_characters_in_message(self):
        """Test message with all supported special characters."""
        cover_img = create_test_image(300, 300)
        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            cover_img.save(f.name)
            cover_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.txt') as f:
            f.write(b"key")
            f.flush()
            key_path = f.name

        with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as f:
            stego_path = f.name

        try:
            # Message with all supported characters
            message = "HELLO WORLD 123! @#$%&+="

            encoded = encoding.encode(message)
            encrypted = crypto.encrypt_with_key_file(encoded, key_path)
            image.create_stego_image(
                cover_path,
                encrypted['nonce'],
                encrypted['ciphertext'],
                stego_path
            )

            extracted_nonce, extracted_ciphertext = image.extract_from_stego_image(stego_path)
            decrypted = crypto.decrypt_with_key_file(
                extracted_nonce,
                extracted_ciphertext,
                key_path
            )
            revealed = encoding.decode(decrypted)

            assert revealed == message

        finally:
            Path(cover_path).unlink()
            Path(key_path).unlink()
            Path(stego_path).unlink(missing_ok=True)
