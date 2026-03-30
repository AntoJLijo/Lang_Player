import sys
import json
import vlc
from PyQt5 import QtWidgets, QtCore, QtGui, QtNetwork
from selection_page import FileSelectionPage
from subtitle_manager import SubtitleManager

# MyMemory translation API
TRANSLATE_URL = "https://api.mymemory.translated.net/get"

class TitleBar(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setFixedHeight(32)
        self.setStyleSheet("""
            TitleBar {
                background-color: black;
                color: white;
            }
            QPushButton {
                background-color: transparent;
                border: none;
                color: white;
                font-size: 14px;
                padding: 0 8px;
            }
            QPushButton:hover {
                background-color: rgba(255,255,255,30);
            }
            QPushButton#close:hover {
                background-color: #e81123;
            }
        """)

        layout = QtWidgets.QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(0)

        self.title_label = QtWidgets.QLabel("Language Learning Player")
        self.title_label.setStyleSheet("color: white; font-weight: bold;")
        layout.addWidget(self.title_label)

        layout.addStretch()

        self.min_btn = QtWidgets.QPushButton("—")
        self.min_btn.setObjectName("minimize")
        self.min_btn.clicked.connect(self.parent.showMinimized)
        layout.addWidget(self.min_btn)

        self.close_btn = QtWidgets.QPushButton("✕")
        self.close_btn.setObjectName("close")
        self.close_btn.clicked.connect(self.parent.close)
        layout.addWidget(self.close_btn)

        self.drag_pos = None

    def mousePressEvent(self, event):
        if event.button() == QtCore.Qt.LeftButton:
            self.drag_pos = event.globalPos() - self.parent.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == QtCore.Qt.LeftButton and self.drag_pos is not None:
            self.parent.move(event.globalPos() - self.drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_pos = None


class SubtitleWindow(QtWidgets.QWidget):
    """A frameless, always‑on‑top window that displays combined subtitles."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(QtCore.Qt.Tool | QtCore.Qt.FramelessWindowHint | QtCore.Qt.WindowStaysOnTopHint)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.setAttribute(QtCore.Qt.WA_ShowWithoutActivating)

        self.label = QtWidgets.QLabel(self)
        self.label.setAlignment(QtCore.Qt.AlignCenter)
        self.label.setWordWrap(True)
        self.label.setOpenExternalLinks(False)
        self.label.linkActivated.connect(self.on_link_activated)

        self.label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 18px;
                background: transparent;
                border: none;
            }
        """)
        self.label.setFocusPolicy(QtCore.Qt.NoFocus)

        self.hide()

    def set_html(self, html):
        self.label.setText(html)
        self.label.adjustSize()
        self.resize(self.label.size())

    def on_link_activated(self, url):
        self.parent().on_word_clicked(url)

    def resize_to_content(self):
        self.label.adjustSize()
        self.resize(self.label.size())


class TranslationDialog(QtWidgets.QDialog):
    """Frameless, glassy, translucent popup with bold white text."""
    def __init__(self, word, translation, parent=None):
        super().__init__(parent)
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint | QtCore.Qt.Dialog)
        self.setModal(True)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.resize(400, 200)

        self.setStyleSheet("""
            QDialog {
                background-color: rgba(42, 26, 58, 180);
                border-radius: 15px;
            }
            QLabel {
                color: white;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton {
                background-color: #a855f7;
                color: white;
                border-radius: 8px;
                padding: 6px;
                min-width: 80px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c084fc;
            }
        """)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)

        word_label = QtWidgets.QLabel(f"<b>{word}</b>")
        word_label.setAlignment(QtCore.Qt.AlignCenter)
        word_label.setStyleSheet("font-size: 18px; color: white;")
        layout.addWidget(word_label)

        trans_label = QtWidgets.QLabel(translation)
        trans_label.setAlignment(QtCore.Qt.AlignCenter)
        trans_label.setWordWrap(True)
        trans_label.setStyleSheet("color: white; font-size: 14px; font-weight: bold;")
        layout.addWidget(trans_label)

        btn_ok = QtWidgets.QPushButton("OK")
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok, alignment=QtCore.Qt.AlignCenter)


class PlayerPage(QtWidgets.QWidget):
    SEEK_STEP = 10
    TIMER_INTERVAL = 100

    # Language settings – CHANGE THESE TO MATCH YOUR LEARNING
    SOURCE_LANG = "de"    # language of the subtitles (ISO 639-1 code)
    TARGET_LANG = "en"    # your native language

    def __init__(self, parent=None):
        super().__init__(parent)
        self.instance = vlc.Instance()
        self.player = self.instance.media_player_new()
        self.sub_manager_target = SubtitleManager()   # target language (e.g., German)
        self.sub_manager_native = SubtitleManager()   # native language (e.g., English)
        self.current_target_text = ""
        self.current_native_text = ""
        self.is_dragging_slider = False
        self.init_ui()

        self.subtitle_window = SubtitleWindow(self.window())

        self.network_manager = QtNetwork.QNetworkAccessManager()
        self.network_manager.finished.connect(self.translation_reply)

    def init_ui(self):
        layout = QtWidgets.QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.video_widget = QtWidgets.QFrame()
        self.video_widget.setStyleSheet("background-color: black;")
        self.video_widget.setMinimumSize(640, 360)
        self.video_widget.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.video_widget.installEventFilter(self)
        layout.addWidget(self.video_widget, 0, 0)
        layout.setRowStretch(0, 1)
        layout.setColumnStretch(0, 1)

        # Control overlay
        self.control_overlay = QtWidgets.QWidget()
        self.control_overlay.setAttribute(QtCore.Qt.WA_TranslucentBackground)
        self.control_overlay.setStyleSheet("""
            background-color: rgba(30, 20, 50, 160);
            border-radius: 20px;
            border: 1px solid rgba(200, 150, 255, 100);
        """)
        self.control_overlay.setFixedHeight(65)

        overlay_layout = QtWidgets.QHBoxLayout(self.control_overlay)
        overlay_layout.setContentsMargins(15, 5, 15, 5)
        overlay_layout.setSpacing(10)

        back_btn = self._icon_button(QtWidgets.QStyle.SP_ArrowBack, self.back_to_selection, "Back")
        overlay_layout.addWidget(back_btn)

        open_btn = self._icon_button(QtWidgets.QStyle.SP_DialogOpenButton, self.open_file, "Open Video")
        overlay_layout.addWidget(open_btn)

        self.play_btn = self._icon_button(QtWidgets.QStyle.SP_MediaPlay, self.play_pause, "Play/Pause (Space)")
        overlay_layout.addWidget(self.play_btn)

        stop_btn = self._icon_button(QtWidgets.QStyle.SP_MediaStop, self.stop, "Stop")
        overlay_layout.addWidget(stop_btn)

        self.time_label = QtWidgets.QLabel("00:00 / 00:00")
        self.time_label.setStyleSheet("color: #f0c0ff; font-weight: bold; font-size: 12pt;")
        self.time_label.setMinimumWidth(120)
        self.time_label.setSizePolicy(QtWidgets.QSizePolicy.Fixed, QtWidgets.QSizePolicy.Fixed)
        overlay_layout.addWidget(self.time_label)

        self.seek_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.seek_slider.setRange(0, 1000)
        self.seek_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 6px; background: rgba(200,150,255,80); border-radius: 3px; }
            QSlider::handle:horizontal { width: 16px; background: #d9b0ff; margin: -5px 0; border-radius: 8px; }
            QSlider::sub-page:horizontal { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #c084fc, stop:1 #a855f7); }
        """)
        overlay_layout.addWidget(self.seek_slider, stretch=1)

        self.volume_btn = self._icon_button(QtWidgets.QStyle.SP_MediaVolume, self.toggle_mute, "Mute")
        overlay_layout.addWidget(self.volume_btn)

        self.volume_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(50)
        self.volume_slider.setMaximumWidth(100)
        self.volume_slider.setStyleSheet("""
            QSlider::groove:horizontal { height: 4px; background: rgba(200,150,255,80); border-radius: 2px; }
            QSlider::handle:horizontal { width: 12px; background: #d9b0ff; margin: -4px 0; border-radius: 6px; }
            QSlider::sub-page:horizontal { background: #c084fc; }
        """)
        self.volume_slider.valueChanged.connect(self.set_volume)
        overlay_layout.addWidget(self.volume_slider)

        self.fullscreen_btn = self._icon_button(QtWidgets.QStyle.SP_TitleBarMaxButton, self.toggle_fullscreen, "Fullscreen (F)")
        overlay_layout.addWidget(self.fullscreen_btn)

        layout.addWidget(self.control_overlay, 0, 0, QtCore.Qt.AlignBottom | QtCore.Qt.AlignHCenter)

        if sys.platform == "win32":
            self.player.set_hwnd(int(self.video_widget.winId()))
        elif sys.platform == "linux":
            self.player.set_xwindow(int(self.video_widget.winId()))
        elif sys.platform == "darwin":
            self.player.set_nsobject(int(self.video_widget.winId()))

        self.update_timer = QtCore.QTimer()
        self.update_timer.setInterval(self.TIMER_INTERVAL)
        self.update_timer.timeout.connect(self.update_ui)

        self.seek_slider.sliderPressed.connect(self.slider_pressed)
        self.seek_slider.sliderReleased.connect(self.slider_released)

        self.setStyleSheet("""
            PlayerPage {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #1e0a3a, stop:1 #0f0520);
            }
        """)

    def _icon_button(self, icon_enum, slot, tooltip):
        btn = QtWidgets.QPushButton()
        btn.setIcon(self.style().standardIcon(icon_enum))
        btn.setIconSize(QtCore.QSize(28, 28))
        btn.setFlat(True)
        btn.setStyleSheet("border: none; background: transparent;")
        btn.setFocusPolicy(QtCore.Qt.NoFocus)
        btn.setToolTip(tooltip)
        btn.clicked.connect(slot)
        return btn

    def eventFilter(self, obj, event):
        if obj == self.video_widget:
            if event.type() == QtCore.QEvent.KeyPress:
                self.keyPressEvent(event)
                return True
            elif event.type() == QtCore.QEvent.Resize:
                self._position_subtitle_window()
                self.control_overlay.raise_()
                return True
        return super().eventFilter(obj, event)

    def open_file(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Video", "",
            "Video Files (*.mp4 *.mkv *.avi *.mov *.flv *.wmv *.m4v *.3gp);;All Files (*)"
        )
        if path:
            media = self.instance.media_new(path)
            self.player.set_media(media)
            self.player.play()
            self.play_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPause))
            self.update_timer.start()
            QtCore.QTimer.singleShot(100, self.control_overlay.raise_)

    def set_video_and_subtitles(self, video_path, target_sub_path, native_sub_path):
        media = self.instance.media_new(video_path)
        self.player.set_media(media)
        self.player.play()
        self.play_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPause))
        self.update_timer.start()
        self.load_subtitles(target_sub_path, native_sub_path)

    def load_subtitles(self, target_path, native_path):
        if target_path and native_path:
            if self.sub_manager_target.load_file(target_path):
                self.current_target_text = ""
            else:
                print(f"[ERROR] Failed to load target subtitle: {target_path}")
            if self.sub_manager_native.load_file(native_path):
                self.current_native_text = ""
            else:
                print(f"[ERROR] Failed to load native subtitle: {native_path}")
            self.subtitle_window.hide()
        else:
            print("[ERROR] Both subtitle files are required.")

    def play_pause(self):
        if self.player.is_playing():
            self.player.pause()
            self.play_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPlay))
        else:
            self.player.play()
            self.play_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPause))
            if not self.update_timer.isActive():
                self.update_timer.start()
            self.control_overlay.raise_()

    def stop(self):
        self.player.stop()
        self.play_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPlay))
        self.update_timer.stop()
        self.seek_slider.setValue(0)
        self.time_label.setText("00:00 / 00:00")
        self.subtitle_window.hide()
        self.current_target_text = ""
        self.current_native_text = ""

    def set_volume(self, value):
        self.player.audio_set_volume(value)
        if value == 0:
            self.volume_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaVolumeMuted))
        else:
            self.volume_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaVolume))

    def toggle_mute(self):
        if self.player.audio_get_volume() == 0:
            self.player.audio_set_volume(50)
            self.volume_slider.setValue(50)
            self.volume_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaVolume))
        else:
            self.player.audio_set_volume(0)
            self.volume_slider.setValue(0)
            self.volume_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaVolumeMuted))

    def toggle_fullscreen(self):
        window = self.window()
        if window.isFullScreen():
            window.showNormal()
            window.title_bar.show()
            self.fullscreen_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_TitleBarMaxButton))
        else:
            window.title_bar.hide()
            window.showFullScreen()
            self.fullscreen_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_TitleBarNormalButton))
        QtCore.QTimer.singleShot(100, self.control_overlay.raise_)

    def update_ui(self):
        try:
            if self.player.is_playing() and not self.is_dragging_slider:
                current = self.player.get_time()
                total = self.player.get_length()
                if total > 0:
                    pos = int((current / total) * 1000)
                    self.seek_slider.setValue(pos)
                    self.time_label.setText(f"{self.ms_to_time_str(current)} / {self.ms_to_time_str(total)}")

                target_text = self.sub_manager_target.get_active_subtitle(current)
                native_text = self.sub_manager_native.get_active_subtitle(current)

                if target_text != self.current_target_text or native_text != self.current_native_text:
                    self.current_target_text = target_text
                    self.current_native_text = native_text
                    if target_text:
                        html = self.combined_html(target_text, native_text)
                        self.subtitle_window.set_html(html)
                        self.subtitle_window.resize_to_content()
                        self._position_subtitle_window()
                        self.subtitle_window.show()
                    else:
                        self.subtitle_window.hide()
        except (OSError, AttributeError) as e:
            print(f"[ERROR] update_ui: {e}")
            if self.update_timer.isActive():
                self.update_timer.stop()

    def combined_html(self, target, native):
        target_html = self.make_clickable(target)
        native_html = f'<div style="color: white; font-size: 16px; margin-top: 5px;">{native}</div>'
        return f'<div style="text-align: center;">{target_html}{native_html}</div>'

    def make_clickable(self, text):
        words = text.split()
        if not words:
            return ""
        from html import escape
        escaped = [escape(w) for w in words]
        return ' '.join(
            f'<a href="{w}" style="text-decoration: none; color: #ff6b6b; font-size: 20px; font-weight: bold;">{w}</a>' for w in escaped
        )

    def on_word_clicked(self, url):
        word = url
        print(f"Clicked word: {word}")

        # Pause the video when a word is clicked
        if self.player.is_playing():
            self.player.pause()
            self.play_btn.setIcon(self.style().standardIcon(QtWidgets.QStyle.SP_MediaPlay))

        self.translate_word(word)

    def translate_word(self, word):
        url = f"{TRANSLATE_URL}?q={word}&langpair={self.SOURCE_LANG}|{self.TARGET_LANG}"
        request = QtNetwork.QNetworkRequest(QtCore.QUrl(url))
        # Store the word with the request
        request.setAttribute(QtNetwork.QNetworkRequest.User, word)
        self.network_manager.get(request)

    def translation_reply(self, reply):
        if reply.error() != QtNetwork.QNetworkReply.NoError:
            QtWidgets.QMessageBox.warning(self, "Translation Error",
                                          f"Could not translate word.\nError: {reply.errorString()}")
            return

        word = reply.request().attribute(QtNetwork.QNetworkRequest.User)
        if not word:
            word = "Word"

        data = reply.readAll().data().decode('utf-8')
        try:
            result = json.loads(data)
            translated = result.get("responseData", {}).get("translatedText")
            if translated and translated != word:
                # Show popup with word and translation
                dialog = TranslationDialog(word, translated, self)
                dialog.exec_()
            else:
                # No meaningful translation
                QtWidgets.QMessageBox.information(self, "Translation", f"No translation found for '{word}'.")
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Error", f"Could not parse translation response: {e}")

    def _position_subtitle_window(self):
        video_rect = self.video_widget.geometry()
        video_global = self.video_widget.mapToGlobal(QtCore.QPoint(0, 0))
        video_rect_global = QtCore.QRect(video_global, video_rect.size())

        control_height = self.control_overlay.height()
        margin = 15
        y = video_rect_global.bottom() - control_height - margin - self.subtitle_window.height()
        y = max(y, video_rect_global.top() + 10)

        x = video_rect_global.center().x() - self.subtitle_window.width() // 2

        self.subtitle_window.move(x, y)
        self.subtitle_window.raise_()

    def slider_pressed(self):
        self.is_dragging_slider = True
        self.update_timer.stop()

    def slider_released(self):
        self.is_dragging_slider = False
        total = self.player.get_length()
        if total > 0:
            pos = self.seek_slider.value() / 1000.0
            self.player.set_time(int(total * pos))
        self.update_timer.start()

    def ms_to_time_str(self, ms):
        sec = ms // 1000
        mins = sec // 60
        hrs = mins // 60
        sec %= 60
        mins %= 60
        if hrs > 0:
            return f"{hrs:02d}:{mins:02d}:{sec:02d}"
        return f"{mins:02d}:{sec:02d}"

    def keyPressEvent(self, event):
        if event.key() == QtCore.Qt.Key_Space:
            self.play_pause()
        elif event.key() == QtCore.Qt.Key_F:
            self.toggle_fullscreen()
        elif event.key() == QtCore.Qt.Key_Escape and self.window().isFullScreen():
            self.toggle_fullscreen()
        elif event.key() == QtCore.Qt.Key_Left:
            self.seek_relative(-self.SEEK_STEP)
        elif event.key() == QtCore.Qt.Key_Right:
            self.seek_relative(self.SEEK_STEP)
        else:
            super().keyPressEvent(event)

    def seek_relative(self, seconds):
        total = self.player.get_length()
        if total > 0:
            cur = self.player.get_time()
            new = max(0, min(total, cur + seconds * 1000))
            self.player.set_time(new)
            self.update_ui()

    def back_to_selection(self):
        self.stop()
        self.player.release()
        self.window().switch_to_selection()


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Language Learning Player")
        self.setGeometry(100, 100, 1000, 700)
        self.setWindowFlags(QtCore.Qt.FramelessWindowHint)
        self.setAttribute(QtCore.Qt.WA_TranslucentBackground)

        central = QtWidgets.QWidget()
        central.setStyleSheet("background-color: black;")
        self.setCentralWidget(central)
        layout = QtWidgets.QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.title_bar = TitleBar(self)
        layout.addWidget(self.title_bar)

        self.stacked_widget = QtWidgets.QStackedWidget()
        layout.addWidget(self.stacked_widget)

        self.selection_page = FileSelectionPage()
        self.player_page = PlayerPage()

        self.stacked_widget.addWidget(self.selection_page)
        self.stacked_widget.addWidget(self.player_page)

    def switch_to_player(self, video_path, target_sub_path, native_sub_path):
        self.player_page.set_video_and_subtitles(video_path, target_sub_path, native_sub_path)
        self.stacked_widget.setCurrentWidget(self.player_page)

    def switch_to_selection(self):
        self.stacked_widget.setCurrentWidget(self.selection_page)


if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())