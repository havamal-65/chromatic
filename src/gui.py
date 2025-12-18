"""
GUI application for Chromatic Steganography.

Provides a user-friendly interface for hiding and revealing messages in images.
"""

import sys
import traceback
from pathlib import Path
from typing import Optional

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QFileDialog, QTabWidget,
    QMessageBox, QFrame, QProgressDialog
)
from PyQt6.QtCore import Qt, QSize, pyqtSignal, QMimeData
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent

from . import encoding, crypto, image
from .text_cleaner import clean_text


class CleaningTextEdit(QTextEdit):
    """QTextEdit that automatically cleans pasted text to remove unsupported characters."""

    def insertFromMimeData(self, source: QMimeData):
        """Override paste to automatically clean text."""
        if source.hasText():
            # Get the pasted text
            text = source.text()

            # Clean it
            cleaned = clean_text(text)

            # Create new mime data with cleaned text
            cleaned_mime = QMimeData()
            cleaned_mime.setText(cleaned)

            # Insert the cleaned text
            super().insertFromMimeData(cleaned_mime)
        else:
            # For non-text data, use default behavior
            super().insertFromMimeData(source)


class DropLabel(QLabel):
    """Label widget that accepts drag-and-drop files."""

    file_dropped = pyqtSignal(str)

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Sunken)
        self.setMinimumSize(400, 200)
        self.setStyleSheet("""
            QLabel {
                background-color: #f0f0f0;
                border: 2px dashed #999;
                border-radius: 5px;
                padding: 20px;
                color: #666;
            }
            QLabel:hover {
                background-color: #e8e8e8;
                border-color: #666;
            }
        """)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            self.file_dropped.emit(file_path)


class ImagePreview(QLabel):
    """Widget for displaying image previews."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(300, 200)
        self.setMaximumSize(400, 300)
        self.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Sunken)
        self.setStyleSheet("background-color: #f0f0f0; padding: 10px;")
        self.setText("No image loaded")

    def set_image(self, file_path: str):
        """Display an image preview."""
        pixmap = QPixmap(file_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(
                self.maximumSize(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            self.setPixmap(scaled)


class HideMessageTab(QWidget):
    """Tab for hiding messages in images."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.cover_image_path: Optional[str] = None
        self.key_file_path: Optional[str] = None
        self.last_directory: str = str(Path.home())

        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout()
        layout.setSpacing(15)

        # Cover image section
        layout.addWidget(QLabel("<b>Cover Image:</b>"))

        img_layout = QHBoxLayout()
        self.cover_drop = DropLabel("Drag & drop image here\nor click 'Select File'")
        self.cover_drop.file_dropped.connect(self.on_cover_image_dropped)
        img_layout.addWidget(self.cover_drop)

        self.cover_preview = ImagePreview()
        img_layout.addWidget(self.cover_preview)

        layout.addLayout(img_layout)

        select_cover_btn = QPushButton("Select Cover Image")
        select_cover_btn.clicked.connect(self.select_cover_image)
        layout.addWidget(select_cover_btn)

        self.capacity_label = QLabel("Capacity: No image loaded")
        layout.addWidget(self.capacity_label)

        # Key file section
        layout.addWidget(QLabel("<b>Key File:</b>"))
        self.key_label = QLabel("No key file selected")
        self.key_label.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Sunken)
        self.key_label.setStyleSheet("padding: 10px; background-color: #f8f8f8;")
        layout.addWidget(self.key_label)

        select_key_btn = QPushButton("Select Key File")
        select_key_btn.clicked.connect(self.select_key_file)
        layout.addWidget(select_key_btn)

        # Message section
        layout.addWidget(QLabel("<b>Message to Hide:</b>"))
        self.message_text = CleaningTextEdit()
        self.message_text.setPlaceholderText(
            "Enter your message here...\n\n"
            "Tip: Unicode characters (like – ' ") are automatically cleaned when pasted!"
        )
        self.message_text.textChanged.connect(self.update_char_count)
        layout.addWidget(self.message_text)

        self.char_count_label = QLabel("Characters: 0")
        layout.addWidget(self.char_count_label)

        # Hide button
        hide_btn = QPushButton("HIDE MESSAGE")
        hide_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 12px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        hide_btn.clicked.connect(self.hide_message)
        layout.addWidget(hide_btn)

        layout.addStretch()
        self.setLayout(layout)

    def select_cover_image(self):
        """Open file dialog to select cover image."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Cover Image",
            self.last_directory,
            "Images (*.png *.jpg *.jpeg *.bmp *.tiff *.webp);;All Files (*.*)"
        )

        if file_path:
            self.on_cover_image_dropped(file_path)

    def on_cover_image_dropped(self, file_path: str):
        """Handle cover image selection."""
        try:
            # Load and validate image
            img_data = image.load_image(file_path)

            self.cover_image_path = file_path
            self.last_directory = str(Path(file_path).parent)

            # Update UI
            self.cover_preview.set_image(file_path)
            self.cover_drop.setText(f"✓ {Path(file_path).name}")

            # Display capacity
            capacity = image.get_capacity(img_data)
            self.capacity_label.setText(
                f"Capacity: {capacity:,} characters available "
                f"({img_data.width}×{img_data.height} pixels)"
            )

            self.update_char_count()

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load image:\n{e}")

    def select_key_file(self):
        """Open file dialog to select key file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Key File",
            self.last_directory,
            "All Files (*.*)"
        )

        if file_path:
            self.key_file_path = file_path
            self.last_directory = str(Path(file_path).parent)
            self.key_label.setText(f"✓ {Path(file_path).name}")

    def update_char_count(self):
        """Update character count display."""
        message = self.message_text.toPlainText()
        char_count = len(message)

        # Check capacity
        if self.cover_image_path:
            try:
                img_data = image.load_image(self.cover_image_path)
                capacity = image.get_capacity(img_data)

                if char_count > capacity:
                    self.char_count_label.setText(
                        f"<font color='red'>Characters: {char_count:,} / {capacity:,} "
                        f"(EXCEEDS CAPACITY!)</font>"
                    )
                elif char_count > capacity * 0.9:
                    self.char_count_label.setText(
                        f"<font color='orange'>Characters: {char_count:,} / {capacity:,} "
                        f"(near limit)</font>"
                    )
                else:
                    self.char_count_label.setText(
                        f"Characters: {char_count:,} / {capacity:,}"
                    )
            except:
                self.char_count_label.setText(f"Characters: {char_count:,}")
        else:
            self.char_count_label.setText(f"Characters: {char_count:,}")

    def hide_message(self):
        """Hide message in image."""
        # Validate inputs
        if not self.cover_image_path:
            QMessageBox.warning(self, "Missing Input", "Please select a cover image.")
            return

        if not self.key_file_path:
            QMessageBox.warning(self, "Missing Input", "Please select a key file.")
            return

        message = self.message_text.toPlainText()
        if not message:
            QMessageBox.warning(self, "Missing Input", "Please enter a message to hide.")
            return

        try:
            # Validate message characters
            is_valid, errors = encoding.validate(message)
            if not is_valid:
                QMessageBox.critical(
                    self,
                    "Invalid Characters",
                    "Message contains unsupported characters:\n\n" + "\n".join(errors[:5])
                )
                return

            # Check capacity
            img_data = image.load_image(self.cover_image_path)
            capacity = image.get_capacity(img_data)
            encoded_size = encoding.calculate_encoded_size(message)

            if encoded_size > capacity:
                QMessageBox.critical(
                    self,
                    "Message Too Long",
                    f"Message is too long for this image.\n\n"
                    f"Required: {encoded_size:,} bytes\n"
                    f"Available: {capacity:,} bytes\n\n"
                    f"Please shorten your message or use a larger image."
                )
                return

            # Select output file
            output_path, _ = QFileDialog.getSaveFileName(
                self,
                "Save Stego Image",
                str(Path(self.last_directory) / "stego_output.png"),
                "PNG Images (*.png)"
            )

            if not output_path:
                return

            # Show progress
            progress = QProgressDialog("Hiding message...", None, 0, 0, self)
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.show()
            QApplication.processEvents()

            try:
                # Encode message
                encoded_msg = encoding.encode(message)

                # Encrypt message
                result = crypto.encrypt_with_key_file(encoded_msg, self.key_file_path)
                nonce = result['nonce']
                ciphertext = result['ciphertext']

                # Create stego image
                image.create_stego_image(
                    self.cover_image_path,
                    nonce,
                    ciphertext,
                    output_path
                )

                progress.close()

                QMessageBox.information(
                    self,
                    "Success",
                    f"Message hidden successfully!\n\nOutput saved to:\n{output_path}"
                )

                self.last_directory = str(Path(output_path).parent)

            except Exception as e:
                progress.close()
                raise

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to hide message:\n\n{e}\n\n{traceback.format_exc()}"
            )


class RevealMessageTab(QWidget):
    """Tab for revealing hidden messages from images."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.stego_image_path: Optional[str] = None
        self.key_file_path: Optional[str] = None
        self.last_directory: str = str(Path.home())

        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        layout = QVBoxLayout()
        layout.setSpacing(15)

        # Stego image section
        layout.addWidget(QLabel("<b>Stego Image (with hidden message):</b>"))

        img_layout = QHBoxLayout()
        self.stego_drop = DropLabel("Drag & drop stego image here\nor click 'Select File'")
        self.stego_drop.file_dropped.connect(self.on_stego_image_dropped)
        img_layout.addWidget(self.stego_drop)

        self.stego_preview = ImagePreview()
        img_layout.addWidget(self.stego_preview)

        layout.addLayout(img_layout)

        select_stego_btn = QPushButton("Select Stego Image")
        select_stego_btn.clicked.connect(self.select_stego_image)
        layout.addWidget(select_stego_btn)

        # Key file section
        layout.addWidget(QLabel("<b>Key File:</b>"))
        self.key_label = QLabel("No key file selected")
        self.key_label.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Sunken)
        self.key_label.setStyleSheet("padding: 10px; background-color: #f8f8f8;")
        layout.addWidget(self.key_label)

        select_key_btn = QPushButton("Select Key File")
        select_key_btn.clicked.connect(self.select_key_file)
        layout.addWidget(select_key_btn)

        # Reveal button
        reveal_btn = QPushButton("REVEAL MESSAGE")
        reveal_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-weight: bold;
                padding: 12px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        reveal_btn.clicked.connect(self.reveal_message)
        layout.addWidget(reveal_btn)

        # Result section
        layout.addWidget(QLabel("<b>Revealed Message:</b>"))
        self.result_text = CleaningTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setPlaceholderText("Hidden message will appear here...")
        layout.addWidget(self.result_text)

        # Action buttons
        btn_layout = QHBoxLayout()

        copy_btn = QPushButton("Copy to Clipboard")
        copy_btn.clicked.connect(self.copy_to_clipboard)
        btn_layout.addWidget(copy_btn)

        save_btn = QPushButton("Save as File")
        save_btn.clicked.connect(self.save_to_file)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

        layout.addStretch()
        self.setLayout(layout)

    def select_stego_image(self):
        """Open file dialog to select stego image."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Stego Image",
            self.last_directory,
            "PNG Images (*.png);;All Images (*.png *.jpg *.jpeg *.bmp);;All Files (*.*)"
        )

        if file_path:
            self.on_stego_image_dropped(file_path)

    def on_stego_image_dropped(self, file_path: str):
        """Handle stego image selection."""
        try:
            # Load and validate image
            image.load_image(file_path)

            self.stego_image_path = file_path
            self.last_directory = str(Path(file_path).parent)

            # Update UI
            self.stego_preview.set_image(file_path)
            self.stego_drop.setText(f"✓ {Path(file_path).name}")

        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load image:\n{e}")

    def select_key_file(self):
        """Open file dialog to select key file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Key File",
            self.last_directory,
            "All Files (*.*)"
        )

        if file_path:
            self.key_file_path = file_path
            self.last_directory = str(Path(file_path).parent)
            self.key_label.setText(f"✓ {Path(file_path).name}")

    def reveal_message(self):
        """Reveal hidden message from stego image."""
        # Validate inputs
        if not self.stego_image_path:
            QMessageBox.warning(self, "Missing Input", "Please select a stego image.")
            return

        if not self.key_file_path:
            QMessageBox.warning(self, "Missing Input", "Please select a key file.")
            return

        # Show progress
        progress = QProgressDialog("Revealing message...", None, 0, 0, self)
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.show()
        QApplication.processEvents()

        try:
            # Extract encrypted message from image
            nonce, ciphertext = image.extract_from_stego_image(self.stego_image_path)

            # Decrypt message
            decrypted = crypto.decrypt_with_key_file(nonce, ciphertext, self.key_file_path)

            # Decode message
            message = encoding.decode(decrypted)

            progress.close()

            # Display result
            self.result_text.setPlainText(message)

            QMessageBox.information(
                self,
                "Success",
                f"Message revealed successfully!\n\nLength: {len(message)} characters"
            )

        except Exception as e:
            progress.close()
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to reveal message:\n\n{e}\n\n"
                f"This could mean:\n"
                f"• Wrong key file\n"
                f"• Image doesn't contain a hidden message\n"
                f"• Image has been modified or corrupted"
            )

    def copy_to_clipboard(self):
        """Copy revealed message to clipboard."""
        text = self.result_text.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            QMessageBox.information(self, "Copied", "Message copied to clipboard!")
        else:
            QMessageBox.warning(self, "No Message", "No message to copy.")

    def save_to_file(self):
        """Save revealed message to a text file."""
        text = self.result_text.toPlainText()
        if not text:
            QMessageBox.warning(self, "No Message", "No message to save.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Message",
            str(Path(self.last_directory) / "revealed_message.txt"),
            "Text Files (*.txt);;All Files (*.*)"
        )

        if file_path:
            try:
                Path(file_path).write_text(text, encoding='utf-8')
                QMessageBox.information(
                    self,
                    "Saved",
                    f"Message saved to:\n{file_path}"
                )
                self.last_directory = str(Path(file_path).parent)
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to save file:\n{e}")


class MainWindow(QMainWindow):
    """Main application window."""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Chromatic - Steganography Application")
        self.setMinimumSize(900, 700)

        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()

        # Title
        title = QLabel("Chromatic Steganography")
        title.setStyleSheet("""
            QLabel {
                font-size: 24px;
                font-weight: bold;
                color: #333;
                padding: 15px;
                background-color: #f5f5f5;
                border-bottom: 2px solid #ddd;
            }
        """)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Tab widget
        tabs = QTabWidget()
        tabs.addTab(HideMessageTab(), "Hide Message")
        tabs.addTab(RevealMessageTab(), "Reveal Message")
        layout.addWidget(tabs)

        # Info footer
        info = QLabel(
            "Hide encrypted messages in images using LSB steganography and ChaCha20 encryption"
        )
        info.setStyleSheet("color: #666; padding: 10px; font-size: 11px;")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(info)

        central_widget.setLayout(layout)


def run_gui():
    """Run the GUI application."""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    window = MainWindow()
    window.show()

    sys.exit(app.exec())
