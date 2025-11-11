# -*- coding: utf-8 -*-

"""
ProLine Counter
A professional, multi-threaded GUI application to count lines of code in a directory.

Author: Gemini AI
Version: 1.0
License: MIT
"""

import sys
import os
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QRadioButton, QCheckBox,
    QFileDialog, QGroupBox, QFrame, QStatusBar
)
from PyQt5.QtGui import QFont, QIcon
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QObject

# --- STYLESHEET (QSS) for a professional, dark theme ---
APP_STYLESHEET = """
    QMainWindow, QWidget {
        background-color: #2E3440;
        color: #D8DEE9;
        font-family: 'Segoe UI', Arial, sans-serif;
    }
    QGroupBox {
        font-size: 14px;
        font-weight: bold;
        color: #88C0D0;
        border: 1px solid #4C566A;
        border-radius: 8px;
        margin-top: 10px;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        subcontrol-position: top center;
        padding: 5px 10px;
        background-color: #3B4252;
        border-radius: 4px;
    }
    QLabel {
        font-size: 12px;
    }
    QLineEdit {
        background-color: #3B4252;
        border: 1px solid #4C566A;
        border-radius: 4px;
        padding: 6px;
        font-size: 12px;
    }
    QLineEdit:focus {
        border-color: #88C0D0;
    }
    QPushButton {
        background-color: #5E81AC;
        color: #ECEFF4;
        border: none;
        border-radius: 4px;
        padding: 8px 16px;
        font-size: 12px;
        font-weight: bold;
    }
    QPushButton:hover {
        background-color: #81A1C1;
    }
    QPushButton:pressed {
        background-color: #4C566A;
    }
    QPushButton#analyzeBtn {
        background-color: #A3BE8C;
        font-size: 14px;
        padding: 10px;
    }
    QPushButton#analyzeBtn:hover {
        background-color: #b4d0a0;
    }
    QRadioButton, QCheckBox {
        font-size: 12px;
    }
    QRadioButton::indicator, QCheckBox::indicator {
        width: 16px;
        height: 16px;
    }
    QStatusBar {
        font-size: 11px;
        color: #A3BE8C;
    }
    #resultFrame {
        background-color: #3B4252;
        border: 1px solid #4C566A;
        border-radius: 8px;
    }
    #resultLabel {
        font-size: 24px;
        font-weight: bold;
        color: #ECEFF4;
    }
    #resultSubLabel {
        font-size: 14px;
        color: #B48EAD;
    }
"""

class AnalysisWorker(QObject):
    """
    Worker thread for performing file analysis to prevent GUI freezing.
    """
    finished = pyqtSignal()
    result_ready = pyqtSignal(int, int) # (total_lines, files_processed)
    error = pyqtSignal(str)
    progress_update = pyqtSignal(str)

    def __init__(self, folder_path, extensions, ignore_blanks):
        super().__init__()
        self.folder_path = folder_path
        self.extensions = extensions
        self.ignore_blanks = ignore_blanks
        self.is_running = True

    def run(self):
        """Main analysis logic."""
        total_lines = 0
        files_processed = 0
        try:
            for root, _, files in os.walk(self.folder_path):
                if not self.is_running:
                    break
                for filename in files:
                    if not self.is_running:
                        break
                    
                    if self.extensions is None or filename.lower().endswith(self.extensions):
                        file_path = os.path.join(root, filename)
                        self.progress_update.emit(f"Scanning: {filename}")
                        total_lines += self._count_lines_in_file(file_path)
                        files_processed += 1
            
            if self.is_running:
                self.result_ready.emit(total_lines, files_processed)

        except Exception as e:
            self.error.emit(f"An error occurred: {e}")
        finally:
            self.finished.emit()

    def _count_lines_in_file(self, file_path):
        """Counts lines in a single file."""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                if not self.ignore_blanks:
                    return len(f.readlines())
                else:
                    return sum(1 for line in f if line.strip())
        except Exception:
            return 0 # Ignore files that cannot be read

    def stop(self):
        self.is_running = False

class ProLineCounter(QMainWindow):
    def __init__(self):
        super().__init__()
        self.thread = None
        self.worker = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle("ProLine Counter")
        self.setWindowIcon(QIcon()) # Add a QIcon if you have an image file
        self.setMinimumSize(600, 550)
        self.setStyleSheet(APP_STYLESHEET)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # --- Folder Selection ---
        folder_layout = QHBoxLayout()
        folder_layout.addWidget(QLabel("Target Directory:"))
        self.folder_path_edit = QLineEdit()
        self.folder_path_edit.setPlaceholderText("Select a folder to analyze...")
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_folder)
        folder_layout.addWidget(self.folder_path_edit)
        folder_layout.addWidget(browse_btn)

        # --- Filter Options ---
        filter_group = self._create_filter_group()

        # --- Additional Options ---
        options_layout = QHBoxLayout()
        self.ignore_blanks_cb = QCheckBox("Ignore blank lines (lines with only whitespace)")
        options_layout.addWidget(self.ignore_blanks_cb)

        # --- Analyze Button ---
        self.analyze_btn = QPushButton("ANALYZE LINES")
        self.analyze_btn.setObjectName("analyzeBtn")
        self.analyze_btn.clicked.connect(self.start_analysis)

        # --- Result Display ---
        result_frame = QFrame()
        result_frame.setObjectName("resultFrame")
        result_layout = QVBoxLayout(result_frame)
        result_layout.setAlignment(Qt.AlignCenter)
        
        self.result_label = QLabel("0")
        self.result_label.setObjectName("resultLabel")
        self.result_label.setAlignment(Qt.AlignCenter)
        
        self.result_sub_label = QLabel("Total Lines")
        self.result_sub_label.setObjectName("resultSubLabel")
        self.result_sub_label.setAlignment(Qt.AlignCenter)
        
        self.files_processed_label = QLabel("Waiting for analysis...")
        self.files_processed_label.setAlignment(Qt.AlignCenter)

        result_layout.addWidget(self.result_label)
        result_layout.addWidget(self.result_sub_label)
        result_layout.addSpacing(10)
        result_layout.addWidget(self.files_processed_label)
        
        # --- Status Bar ---
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # --- Add all widgets to main layout ---
        main_layout.addLayout(folder_layout)
        main_layout.addWidget(filter_group)
        main_layout.addLayout(options_layout)
        main_layout.addStretch()
        main_layout.addWidget(self.analyze_btn)
        main_layout.addWidget(result_frame)

    def _create_filter_group(self):
        """Helper to create the filter options groupbox."""
        group = QGroupBox("File Extension Filter")
        layout = QVBoxLayout(group)
        
        self.all_files_rb = QRadioButton("All Files")
        self.all_files_rb.setChecked(True)
        
        self.delphi_files_rb = QRadioButton("Delphi Files (*.pas, *.dfm, *.dpr)")
        
        custom_layout = QHBoxLayout()
        self.custom_ext_rb = QRadioButton("Custom Extensions:")
        self.custom_ext_edit = QLineEdit()
        self.custom_ext_edit.setPlaceholderText("e.g., .py, .java, .cs")
        self.custom_ext_edit.setEnabled(False)
        self.custom_ext_rb.toggled.connect(self.custom_ext_edit.setEnabled)
        custom_layout.addWidget(self.custom_ext_rb)
        custom_layout.addWidget(self.custom_ext_edit)

        layout.addWidget(self.all_files_rb)
        layout.addWidget(self.delphi_files_rb)
        layout.addLayout(custom_layout)
        return group

    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Directory")
        if folder:
            self.folder_path_edit.setText(folder)

    def start_analysis(self):
        folder_path = self.folder_path_edit.text()
        if not os.path.isdir(folder_path):
            self.status_bar.showMessage("Error: Invalid directory path.", 5000)
            return

        if self.all_files_rb.isChecked():
            extensions = None
        elif self.delphi_files_rb.isChecked():
            extensions = ('.pas', '.dfm', '.dpr')
        else: # Custom
            ext_text = self.custom_ext_edit.text().strip()
            if not ext_text:
                self.status_bar.showMessage("Error: Custom extensions field cannot be empty.", 5000)
                return
            extensions = tuple([ext.strip() for ext in ext_text.replace(' ', ',').split(',') if ext.strip()])

        ignore_blanks = self.ignore_blanks_cb.isChecked()
        
        self.set_ui_enabled(False)
        self.status_bar.showMessage("Analysis started...")
        
        # --- Setup and run the worker thread ---
        self.thread = QThread()
        self.worker = AnalysisWorker(folder_path, extensions, ignore_blanks)
        self.worker.moveToThread(self.thread)
        
        # Connect signals and slots
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.worker.result_ready.connect(self.on_analysis_complete)
        self.worker.error.connect(self.on_analysis_error)
        self.worker.progress_update.connect(lambda msg: self.status_bar.showMessage(msg))
        
        self.thread.start()

    def on_analysis_complete(self, total_lines, files_processed):
        self.result_label.setText(f"{total_lines:,}")
        self.files_processed_label.setText(f"Across {files_processed:,} files")
        self.status_bar.showMessage("Analysis complete.", 5000)
        self.set_ui_enabled(True)

    def on_analysis_error(self, error_message):
        self.status_bar.showMessage(f"Error: {error_message}", 5000)
        self.set_ui_enabled(True)
        self.result_label.setText("Error")
        self.files_processed_label.setText("Analysis failed.")

    def set_ui_enabled(self, enabled):
        """Enable or disable UI elements during analysis."""
        self.folder_path_edit.setEnabled(enabled)
        self.findChild(QGroupBox).setEnabled(enabled)
        self.ignore_blanks_cb.setEnabled(enabled)
        self.analyze_btn.setEnabled(enabled)
        self.analyze_btn.setText("ANALYZE LINES" if enabled else "ANALYZING...")

    def closeEvent(self, event):
        """Ensure the worker thread is stopped on exit."""
        if self.thread and self.thread.isRunning():
            self.worker.stop()
            self.thread.quit()
            self.thread.wait() # Wait for the thread to finish
        event.accept()

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ProLineCounter()
    window.show()
    sys.exit(app.exec_())