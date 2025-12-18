from setuptools import setup, find_packages

setup(
    name="chromatic",
    version="1.0.0",
    description="Desktop steganography application for hiding encrypted messages in images",
    author="Chromatic Team",
    packages=find_packages(),
    install_requires=[
        "Pillow>=10.0.0",
        "cryptography>=41.0.0",
        "PyQt6>=6.5.0",
        "piexif>=1.1.3",
        "numpy>=1.24.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "chromatic=src.main:main",
        ],
    },
    python_requires=">=3.8",
)
