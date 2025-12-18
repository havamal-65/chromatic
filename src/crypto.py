"""
Cryptography module for message encryption and decryption.

Uses ChaCha20 stream cipher with SHA-256 key derivation.
"""

import hashlib
import secrets
from pathlib import Path
from typing import Tuple, Dict
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms


# Constants
KEY_SIZE = 32  # 256 bits
NONCE_SIZE = 16  # 128 bits for ChaCha20


def derive_key(file_path: str) -> bytes:
    """
    Derive a 256-bit encryption key from a file using SHA-256.

    Args:
        file_path: Path to the key file

    Returns:
        32-byte key derived from file contents

    Raises:
        FileNotFoundError: If key file doesn't exist
        ValueError: If key file is empty
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Key file not found: {file_path}")

    if not path.is_file():
        raise ValueError(f"Key path is not a file: {file_path}")

    # Read entire file
    file_data = path.read_bytes()

    if len(file_data) == 0:
        raise ValueError(f"Key file is empty: {file_path}")

    # Compute SHA-256 hash
    key = hashlib.sha256(file_data).digest()

    return key


def generate_nonce() -> bytes:
    """
    Generate a cryptographically secure random nonce.

    Returns:
        16-byte random nonce
    """
    return secrets.token_bytes(NONCE_SIZE)


def encrypt(plaintext: bytes, key: bytes) -> Dict[str, bytes]:
    """
    Encrypt plaintext using ChaCha20.

    Args:
        plaintext: Message bytes to encrypt
        key: 32-byte encryption key

    Returns:
        Dictionary with 'nonce' and 'ciphertext' keys

    Raises:
        ValueError: If key is not 32 bytes
    """
    if len(key) != KEY_SIZE:
        raise ValueError(f"Key must be {KEY_SIZE} bytes, got {len(key)}")

    # Generate random nonce
    nonce = generate_nonce()

    # Create ChaCha20 cipher
    algorithm = algorithms.ChaCha20(key, nonce)
    cipher = Cipher(algorithm, mode=None)
    encryptor = cipher.encryptor()

    # Encrypt
    ciphertext = encryptor.update(plaintext)

    return {
        'nonce': nonce,
        'ciphertext': ciphertext
    }


def decrypt(nonce: bytes, ciphertext: bytes, key: bytes) -> bytes:
    """
    Decrypt ciphertext using ChaCha20.

    Args:
        nonce: 16-byte nonce used during encryption
        ciphertext: Encrypted message bytes
        key: 32-byte encryption key

    Returns:
        Decrypted plaintext bytes

    Raises:
        ValueError: If key or nonce have incorrect sizes
    """
    if len(key) != KEY_SIZE:
        raise ValueError(f"Key must be {KEY_SIZE} bytes, got {len(key)}")

    if len(nonce) != NONCE_SIZE:
        raise ValueError(f"Nonce must be {NONCE_SIZE} bytes, got {len(nonce)}")

    # Create ChaCha20 cipher
    algorithm = algorithms.ChaCha20(key, nonce)
    cipher = Cipher(algorithm, mode=None)
    decryptor = cipher.decryptor()

    # Decrypt
    plaintext = decryptor.update(ciphertext)

    return plaintext


def encrypt_with_key_file(plaintext: bytes, key_file_path: str) -> Dict[str, bytes]:
    """
    Convenience function to encrypt using a key file path.

    Args:
        plaintext: Message bytes to encrypt
        key_file_path: Path to key file

    Returns:
        Dictionary with 'nonce' and 'ciphertext' keys
    """
    key = derive_key(key_file_path)
    return encrypt(plaintext, key)


def decrypt_with_key_file(nonce: bytes, ciphertext: bytes, key_file_path: str) -> bytes:
    """
    Convenience function to decrypt using a key file path.

    Args:
        nonce: 16-byte nonce used during encryption
        ciphertext: Encrypted message bytes
        key_file_path: Path to key file

    Returns:
        Decrypted plaintext bytes
    """
    key = derive_key(key_file_path)
    return decrypt(nonce, ciphertext, key)
