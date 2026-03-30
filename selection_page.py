import sys
from PyQt5 import QtWidgets, QtCore, QtGui

class GlassButton(QtWidgets.QPushButton):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setStyleSheet("""
            GlassButton {
                background-color: rgba(60, 40, 80, 120);
                color: #FF5CF4;
                border: 1px solid rgba(255, 92, 244, 150);
                border-radius: 12px;
                padding: 10px 20px;
                font-size: 14pt;
                font-weight: bold;
                text-shadow: 0 0 8px #FF5CF4;
            }
            GlassButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #6a1b9a, stop:1 #8e24aa);
                color: white;
                border: 1px solid #c084fc;
                text-shadow: 0 0 12px white;
            }
            GlassButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4a0072, stop:1 #6a1b9a);
            }
            GlassButton:disabled {
                background-color: rgba(80, 60, 100, 100);
                color: #aaa;
                border: 1px solid #aaa;
                text-shadow: none;
            }
        """)

class FileSelectionPage(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QtWidgets.QVBoxLayout(self)
        layout.setAlignment(QtCore.Qt.AlignCenter)
        layout.setSpacing(25)

        title = QtWidgets.QLabel("Language Learning Player")
        title.setStyleSheet("""
            font-size: 32pt;
            font-weight: bold;
            color: #BA02AF;
            text-shadow: 0 0 12px #BA02AF, 0 0 20px #BA02AF;
        """)
        title.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(title)

        # Video selection
        self.video_path = ""
        self.video_button = GlassButton("Select Video File")
        self.video_button.clicked.connect(self.select_video)
        self.video_label = QtWidgets.QLabel("No video selected")
        self.video_label.setStyleSheet("color: #aaa;")
        layout.addWidget(self.video_button)
        layout.addWidget(self.video_label)

        # Target language subtitle (the one you're learning)
        self.target_path = ""
        self.target_button = GlassButton("Select Target Subtitle (Language You're Learning)")
        self.target_button.clicked.connect(self.select_target)
        self.target_label = QtWidgets.QLabel("No target subtitle selected")
        self.target_label.setStyleSheet("color: #aaa;")
        layout.addWidget(self.target_button)
        layout.addWidget(self.target_label)

        # Native language subtitle (your native language)
        self.native_path = ""
        self.native_button = GlassButton("Select Native Subtitle (Your Language)")
        self.native_button.clicked.connect(self.select_native)
        self.native_label = QtWidgets.QLabel("No native subtitle selected")
        self.native_label.setStyleSheet("color: #aaa;")
        layout.addWidget(self.native_button)
        layout.addWidget(self.native_label)

        # Start button
        self.start_button = GlassButton("Start Learning")
        self.start_button.clicked.connect(self.start_learning)
        self.start_button.setEnabled(False)
        layout.addWidget(self.start_button)

        self.setStyleSheet("FileSelectionPage { background-color: black; }")

    def select_video(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Video", "",
            "Video Files (*.mp4 *.mkv *.avi *.mov *.flv *.wmv *.m4v *.3gp);;All Files (*)"
        )
        if path:
            self.video_path = path
            self.video_label.setText(f"Video: {path.split('/')[-1]}")
            self.update_start_button()

    def select_target(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Target Subtitle", "", "Subtitle Files (*.srt);;All Files (*)"
        )
        if path:
            self.target_path = path
            self.target_label.setText(f"Target: {path.split('/')[-1]}")
            self.update_start_button()

    def select_native(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Native Subtitle", "", "Subtitle Files (*.srt);;All Files (*)"
        )
        if path:
            self.native_path = path
            self.native_label.setText(f"Native: {path.split('/')[-1]}")
            self.update_start_button()

    def update_start_button(self):
        self.start_button.setEnabled(bool(self.video_path and self.target_path and self.native_path))

    def start_learning(self):
        self.window().switch_to_player(self.video_path, self.target_path, self.native_path)