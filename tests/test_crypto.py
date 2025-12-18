"""
Unit tests for the cryptography module.
"""

import pytest
import tempfile
import hashlib
from pathlib import Path
from src import crypto


class TestKeyDerivation:
    """Tests for key derivation from files."""

    def test_derive_key_from_file(self):
        """Test deriving key from a file."""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test key content")
            f.flush()
            key_path = f.name

        try:
            key = crypto.derive_key(key_path)
            assert len(key) == 32  # 256 bits
            assert isinstance(key, bytes)

            # Verify it's the SHA-256 hash
            expected = hashlib.sha256(b"test key content").digest()
            assert key == expected
        finally:
            Path(key_path).unlink()

    def test_derive_key_consistent(self):
        """Test that deriving key from same file gives same result."""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"test content")
            f.flush()
            key_path = f.name

        try:
            key1 = crypto.derive_key(key_path)
            key2 = crypto.derive_key(key_path)
            assert key1 == key2
        finally:
            Path(key_path).unlink()

    def test_derive_key_different_files(self):
        """Test that different files produce different keys."""
        with tempfile.NamedTemporaryFile(delete=False) as f1:
            f1.write(b"content1")
            f1.flush()
            path1 = f1.name

        with tempfile.NamedTemporaryFile(delete=False) as f2:
            f2.write(b"content2")
            f2.flush()
            path2 = f2.name

        try:
            key1 = crypto.derive_key(path1)
            key2 = crypto.derive_key(path2)
            assert key1 != key2
        finally:
            Path(path1).unlink()
            Path(path2).unlink()

    def test_derive_key_nonexistent_file(self):
        """Test that nonexistent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            crypto.derive_key("/nonexistent/file/path.txt")

    def test_derive_key_empty_file(self):
        """Test that empty file raises ValueError."""
        with tempfile.NamedTemporaryFile(delete=False) as f:
            key_path = f.name  # Create empty file

        try:
            with pytest.raises(ValueError) as exc_info:
                crypto.derive_key(key_path)
            assert "empty" in str(exc_info.value).lower()
        finally:
            Path(key_path).unlink()

    def test_derive_key_directory_raises(self):
        """Test that passing a directory raises ValueError."""
        with tempfile.TemporaryDirectory() as tmpdir:
            with pytest.raises(ValueError):
                crypto.derive_key(tmpdir)


class TestNonceGeneration:
    """Tests for nonce generation."""

    def test_generate_nonce_size(self):
        """Test that nonce is correct size."""
        nonce = crypto.generate_nonce()
        assert len(nonce) == 16  # 96 bits

    def test_generate_nonce_is_bytes(self):
        """Test that nonce is bytes type."""
        nonce = crypto.generate_nonce()
        assert isinstance(nonce, bytes)

    def test_generate_nonce_unique(self):
        """Test that generated nonces are unique."""
        nonces = [crypto.generate_nonce() for _ in range(100)]
        # All nonces should be unique
        assert len(set(nonces)) == len(nonces)


class TestEncryption:
    """Tests for encryption."""

    def test_encrypt_basic(self):
        """Test basic encryption."""
        plaintext = b"Hello, World!"
        key = crypto.generate_nonce() + crypto.generate_nonce()  # 32 bytes

        result = crypto.encrypt(plaintext, key)

        assert 'nonce' in result
        assert 'ciphertext' in result
        assert len(result['nonce']) == 16
        assert len(result['ciphertext']) == len(plaintext)
        assert result['ciphertext'] != plaintext  # Should be encrypted

    def test_encrypt_empty_plaintext(self):
        """Test encrypting empty plaintext."""
        plaintext = b""
        key = crypto.generate_nonce() + crypto.generate_nonce()

        result = crypto.encrypt(plaintext, key)

        assert 'nonce' in result
        assert 'ciphertext' in result
        assert len(result['ciphertext']) == 0

    def test_encrypt_invalid_key_size(self):
        """Test that invalid key size raises ValueError."""
        plaintext = b"test"
        short_key = b"short"

        with pytest.raises(ValueError) as exc_info:
            crypto.encrypt(plaintext, short_key)
        assert "32 bytes" in str(exc_info.value)

    def test_encrypt_different_nonces(self):
        """Test that encrypting same plaintext produces different nonces."""
        plaintext = b"Hello, World!"
        key = crypto.generate_nonce() + crypto.generate_nonce()

        result1 = crypto.encrypt(plaintext, key)
        result2 = crypto.encrypt(plaintext, key)

        assert result1['nonce'] != result2['nonce']
        assert result1['ciphertext'] != result2['ciphertext']


class TestDecryption:
    """Tests for decryption."""

    def test_decrypt_basic(self):
        """Test basic decryption."""
        plaintext = b"Hello, World!"
        key = crypto.generate_nonce() + crypto.generate_nonce()

        encrypted = crypto.encrypt(plaintext, key)
        decrypted = crypto.decrypt(encrypted['nonce'], encrypted['ciphertext'], key)

        assert decrypted == plaintext

    def test_decrypt_empty_ciphertext(self):
        """Test decrypting empty ciphertext."""
        key = crypto.generate_nonce() + crypto.generate_nonce()

        encrypted = crypto.encrypt(b"", key)
        decrypted = crypto.decrypt(encrypted['nonce'], encrypted['ciphertext'], key)

        assert decrypted == b""

    def test_decrypt_wrong_key(self):
        """Test that wrong key produces garbage (not the original plaintext)."""
        plaintext = b"Hello, World!"
        key1 = crypto.generate_nonce() + crypto.generate_nonce()
        key2 = b"x" * 32  # Different 32-byte key

        encrypted = crypto.encrypt(plaintext, key1)
        decrypted = crypto.decrypt(encrypted['nonce'], encrypted['ciphertext'], key2)

        assert decrypted != plaintext  # Should be garbage

    def test_decrypt_invalid_key_size(self):
        """Test that invalid key size raises ValueError."""
        nonce = crypto.generate_nonce()
        ciphertext = b"encrypted"
        short_key = b"short"

        with pytest.raises(ValueError) as exc_info:
            crypto.decrypt(nonce, ciphertext, short_key)
        assert "32 bytes" in str(exc_info.value)

    def test_decrypt_invalid_nonce_size(self):
        """Test that invalid nonce size raises ValueError."""
        key = crypto.generate_nonce() + crypto.generate_nonce()
        short_nonce = b"short"
        ciphertext = b"encrypted"

        with pytest.raises(ValueError) as exc_info:
            crypto.decrypt(short_nonce, ciphertext, key)
        assert "16 bytes" in str(exc_info.value)


class TestRoundTrip:
    """Tests for encryption/decryption round trips."""

    def test_roundtrip_simple(self):
        """Test round trip with simple data."""
        original = b"Hello, World!"
        key = crypto.generate_nonce() + crypto.generate_nonce()

        encrypted = crypto.encrypt(original, key)
        decrypted = crypto.decrypt(encrypted['nonce'], encrypted['ciphertext'], key)

        assert decrypted == original

    def test_roundtrip_long_data(self):
        """Test round trip with long data."""
        original = b"A" * 10000
        key = crypto.generate_nonce() + crypto.generate_nonce()

        encrypted = crypto.encrypt(original, key)
        decrypted = crypto.decrypt(encrypted['nonce'], encrypted['ciphertext'], key)

        assert decrypted == original

    def test_roundtrip_binary_data(self):
        """Test round trip with binary data."""
        original = bytes(range(256))
        key = crypto.generate_nonce() + crypto.generate_nonce()

        encrypted = crypto.encrypt(original, key)
        decrypted = crypto.decrypt(encrypted['nonce'], encrypted['ciphertext'], key)

        assert decrypted == original


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_encrypt_with_key_file(self):
        """Test encrypting with key file."""
        plaintext = b"Hello, World!"

        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"key content")
            f.flush()
            key_path = f.name

        try:
            result = crypto.encrypt_with_key_file(plaintext, key_path)

            assert 'nonce' in result
            assert 'ciphertext' in result
            assert result['ciphertext'] != plaintext
        finally:
            Path(key_path).unlink()

    def test_decrypt_with_key_file(self):
        """Test decrypting with key file."""
        plaintext = b"Hello, World!"

        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"key content")
            f.flush()
            key_path = f.name

        try:
            encrypted = crypto.encrypt_with_key_file(plaintext, key_path)
            decrypted = crypto.decrypt_with_key_file(
                encrypted['nonce'],
                encrypted['ciphertext'],
                key_path
            )

            assert decrypted == plaintext
        finally:
            Path(key_path).unlink()

    def test_roundtrip_with_key_file(self):
        """Test full round trip using key file functions."""
        original = b"Hello, World!"

        with tempfile.NamedTemporaryFile(delete=False) as f:
            f.write(b"my secret key")
            f.flush()
            key_path = f.name

        try:
            encrypted = crypto.encrypt_with_key_file(original, key_path)
            decrypted = crypto.decrypt_with_key_file(
                encrypted['nonce'],
                encrypted['ciphertext'],
                key_path
            )

            assert decrypted == original
        finally:
            Path(key_path).unlink()
