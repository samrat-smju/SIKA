"""SIKA desktop user interface."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .orb import FloatingOrb
from .skills.registry import SkillRegistry
from .voice import ListenWorker, SpeechOutput


class SikaWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SIKA — Voice Desktop Assistant")
        self.resize(1120, 760)
        self.setMinimumSize(900, 620)
        self.skills = SkillRegistry()
        self.speech = SpeechOutput(self)
        self.speech.failed.connect(self._on_speech_error)
        self.speech.finished.connect(self._on_speech_finished)
        self.listener: ListenWorker | None = None
        self.orb = FloatingOrb()
        self.orb.activated.connect(self._toggle_visibility)
        self._build_ui()
        self.orb.show()
        QTimer.singleShot(0, self._position_orb)
        self._add_message("SIKA", "Hello! I'm SIKA. Speak or type a command. Try ‘open Calculator’ or ‘search for Python tutorials’. I’ll only perform actions from my approved skill list.")

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(22, 28, 22, 22)
        logo = QLabel("◈  SIKA")
        logo.setObjectName("logo")
        side.addWidget(logo)
        sub = QLabel("VOICE DESKTOP ASSISTANT")
        sub.setObjectName("subtle")
        side.addWidget(sub)
        side.addSpacing(42)
        side_title = QLabel("QUICK COMMANDS")
        side_title.setObjectName("section")
        side.addWidget(side_title)
        for item in ["Open Notepad", "Open Calculator", "Open File Explorer", "Open Downloads", "Tell me the time", "Search for Python tutorials"]:
            label = QLabel("•  " + item)
            label.setObjectName("quick")
            side.addWidget(label)
        side.addStretch(1)
        safety = QLabel("SAFE MODE\nOnly approved actions run on your PC. Unknown requests stay as chat until a skill is added.")
        safety.setObjectName("safety")
        safety.setWordWrap(True)
        side.addWidget(safety)
        outer.addWidget(sidebar)

        main = QWidget()
        layout = QVBoxLayout(main)
        layout.setContentsMargins(34, 28, 34, 28)
        layout.setSpacing(16)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        eyebrow = QLabel("YOUR PERSONAL DESKTOP ASSISTANT")
        eyebrow.setObjectName("eyebrow")
        heading = QLabel("What can I help you do?")
        heading.setObjectName("heading")
        titles.addWidget(eyebrow)
        titles.addWidget(heading)
        header.addLayout(titles)
        header.addStretch(1)
        self.status = QLabel("●  READY")
        self.status.setObjectName("ready")
        header.addWidget(self.status, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addLayout(header)

        self.chat = QScrollArea()
        self.chat.setWidgetResizable(True)
        self.chat.setObjectName("chat")
        self.chat_content = QWidget()
        self.chat_layout = QVBoxLayout(self.chat_content)
        self.chat_layout.setContentsMargins(18, 18, 18, 18)
        self.chat_layout.setSpacing(12)
        self.chat_layout.addStretch(1)
        self.chat.setWidget(self.chat_content)
        layout.addWidget(self.chat, 1)

        controls = QHBoxLayout()
        controls.setSpacing(10)
        self.language = QComboBox()
        self.language.addItem("English (US)", "en-US")
        self.language.addItem("বাংলা (Bangladesh)", "bn-BD")
        self.language.setObjectName("language")
        controls.addWidget(self.language)
        self.mic_button = QPushButton("●  Speak")
        self.mic_button.setObjectName("mic")
        self.mic_button.clicked.connect(self.listen)
        controls.addWidget(self.mic_button)
        self.speak_button = QPushButton("Voice replies: ON")
        self.speak_button.setObjectName("toggle")
        self.speak_button.setCheckable(True)
        self.speak_button.setChecked(True)
        self.speak_button.toggled.connect(self._toggle_speech)
        controls.addWidget(self.speak_button)
        layout.addLayout(controls)

        composer = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setObjectName("input")
        self.input.setPlaceholderText("Type a command or use the microphone…")
        self.input.returnPressed.connect(self.send_text)
        composer.addWidget(self.input, 1)
        send = QPushButton("Send  →")
        send.setObjectName("send")
        send.clicked.connect(self.send_text)
        composer.addWidget(send)
        layout.addLayout(composer)

        foot = QLabel("SIKA 0.1.0  •  Push-to-talk  •  Allowlisted desktop skills")
        foot.setObjectName("subtle")
        layout.addWidget(foot)
        outer.addWidget(main, 1)
        self.setCentralWidget(root)
        self.setStyleSheet(STYLES)


    def _set_status(self, text: str) -> None:
        self.status.setText(text)
        normalized = text.lower()
        if "listening" in normalized or "microphone" in normalized:
            state = "listening"
        elif "transcrib" in normalized or "thinking" in normalized or "speaking" in normalized or "captured" in normalized:
            state = "thinking"
        elif "issue" in normalized or "failed" in normalized or "error" in normalized:
            state = "error"
        elif "approval" in normalized:
            state = "approval"
        elif "done" in normalized:
            state = "done"
        elif "working" in normalized or "starting" in normalized:
            state = "working"
        else:
            state = "idle"
        self.orb.set_state(state)

    def _position_orb(self) -> None:
        screen = QApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            self.orb.move(area.right() - self.orb.width() - 28, area.top() + 90)

    def _toggle_visibility(self) -> None:
        if self.isVisible():
            self.hide()
            return
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _add_message(self, sender: str, text: str) -> None:
        card = QFrame()
        card.setObjectName("message")
        box = QVBoxLayout(card)
        box.setContentsMargins(14, 10, 14, 10)
        who = QLabel(sender)
        who.setObjectName("sender")
        body = QLabel(text)
        body.setObjectName("body")
        body.setWordWrap(True)
        box.addWidget(who)
        box.addWidget(body)
        # Insert above the stretch at the bottom to keep messages top-aligned.
        self.chat_layout.insertWidget(max(0, self.chat_layout.count() - 1), card)
        self.chat.verticalScrollBar().setValue(self.chat.verticalScrollBar().maximum())

    def send_text(self) -> None:
        command = self.input.text().strip()
        if not command:
            return
        self.input.clear()
        self._handle_command(command)

    def _handle_command(self, command: str) -> None:
        self._add_message("YOU", command)
        result = self.skills.dispatch(command)
        if result.handled:
            answer = result.message
        else:
            answer = "I understood your request, but I don't have a skill for that yet. I won't run arbitrary system commands. Add a reviewed skill to teach me this action."
        self._add_message("SIKA", answer)
        if self.speak_button.isChecked():
            self._set_status("●  SPEAKING")
            self.speech.speak(answer)
        else:
            self.status.setText("●  READY")

    def listen(self) -> None:
        if self.listener is not None and self.listener.isRunning():
            return
        self.speech.stop()
        language = self.language.currentData()
        self.listener = ListenWorker(language, self)
        self.listener.status.connect(self.status.setText)
        self.listener.transcript.connect(self._on_transcript)
        self.listener.failed.connect(self._on_voice_error)
        self.listener.finished.connect(lambda: self.mic_button.setEnabled(True))
        self.mic_button.setEnabled(False)
        self.status.setText("●  STARTING MICROPHONE")
        self.listener.start()

    def _on_transcript(self, transcript: str) -> None:
        self.status.setText("●  COMMAND CAPTURED")
        self._handle_command(transcript)
        self.status.setText("●  READY")

    def _on_voice_error(self, message: str) -> None:
        self._add_message("SIKA", message)
        self.status.setText("●  VOICE INPUT ISSUE")

    def _on_speech_finished(self) -> None:
        if self.status.text() == "●  SPEAKING":
            self.status.setText("●  READY")

    def _on_speech_error(self, message: str) -> None:
        self._add_message("SIKA", message)
        self.status.setText("●  SPEECH OUTPUT ISSUE")

    def _toggle_speech(self, enabled: bool) -> None:
        self.speak_button.setText("Voice replies: ON" if enabled else "Voice replies: OFF")
        if not enabled:
            self.speech.stop()
            self.status.setText("●  READY")

    def closeEvent(self, event) -> None:
        self.orb.close()
        self.speech.stop()
        if self.listener is not None and self.listener.isRunning():
            self.listener.requestInterruption()
            self.listener.wait(23000)
        self.speech.wait(1500)
        event.accept()


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("SIKA")
    app.setFont(QFont("Segoe UI", 10))
    window = SikaWindow()
    window.show()
    sys.exit(app.exec())


STYLES = """
QWidget#root { background: #0a0f1b; color: #e8edf7; }
QFrame#sidebar { background: #0d1423; border-right: 1px solid #202b40; }
QLabel#logo { color: #c4c0ff; font-size: 25px; font-weight: 800; letter-spacing: 2px; }
QLabel#subtle { color: #7887a1; font-size: 10px; letter-spacing: 1px; }
QLabel#section { color: #7b8aa5; font-size: 10px; font-weight: 700; letter-spacing: 2px; margin-bottom: 10px; }
QLabel#quick { color: #b6c1d5; padding: 8px 2px; font-size: 12px; }
QLabel#safety { color: #9cceb9; background: #122a28; border: 1px solid #28564d; border-radius: 10px; padding: 12px; font-size: 10px; }
QLabel#eyebrow { color: #8e9bb5; font-size: 10px; letter-spacing: 2px; font-weight: 700; }
QLabel#heading { color: #f0f2ff; font-size: 26px; font-weight: 700; }
QLabel#ready { color: #78ddb7; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
QScrollArea#chat { background: #0e1626; border: 1px solid #27354d; border-radius: 14px; }
QFrame#message { background: #151f32; border: 1px solid #2b3a54; border-radius: 10px; }
QLabel#sender { color: #a69eff; font-size: 10px; font-weight: 800; letter-spacing: 1px; }
QLabel#body { color: #d0d9e8; font-size: 12px; }
QLineEdit#input { background: #111b2d; color: #f0f4ff; border: 1px solid #354563; border-radius: 9px; padding: 13px; font-size: 12px; }
QComboBox#language { background: #111b2d; color: #dce5f4; border: 1px solid #354563; border-radius: 8px; padding: 9px; min-width: 150px; }
QPushButton { border: 0; border-radius: 9px; padding: 11px 15px; font-weight: 700; }
QPushButton#mic { background: #322d68; color: #e1ddff; }
QPushButton#toggle { background: #1a2b3a; color: #bad9e6; }
QPushButton#toggle:checked { background: #17382f; color: #8ee0be; }
QPushButton#send { background: #756cf0; color: white; }
QPushButton:disabled { background: #30384a; color: #7f8aa0; }
"""
