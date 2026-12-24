"""Speech input and non-blocking speech output helpers.

Recognition uses Google's online speech service through SpeechRecognition.
Text-to-speech runs on a worker thread so the Qt interface stays responsive.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject, QThread, Signal


class ListenWorker(QThread):
    """Capture one short utterance and emit its recognized transcript."""

    transcript = Signal(str)
    failed = Signal(str)
    status = Signal(str)

    def __init__(self, language: str = "en-US", parent=None) -> None:
        super().__init__(parent)
        self.language = language

    def run(self) -> None:
        try:
            import speech_recognition as sr
        except ImportError:
            self.failed.emit("SpeechRecognition is not installed. Run: pip install -r requirements.txt")
            return

        try:
            recognizer = sr.Recognizer()
            # Bound the microphone and HTTP request durations so shutdown is predictable.
            recognizer.operation_timeout = 8
            self.status.emit("Adjusting microphone…")
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.35)
                self.status.emit("Listening… speak now")
                audio = recognizer.listen(source, timeout=4, phrase_time_limit=10)
            if self.isInterruptionRequested():
                return
            self.status.emit("Transcribing speech…")
            text = recognizer.recognize_google(audio, language=self.language)
            if not self.isInterruptionRequested() and text.strip():
                self.transcript.emit(text.strip())
        except Exception as exc:  # noqa: BLE001 - audio drivers raise platform-specific exceptions.
            if not self.isInterruptionRequested():
                self.failed.emit(self._friendly_error(exc))

    @staticmethod
    def _friendly_error(error: Exception) -> str:
        try:
            import speech_recognition as sr

            if isinstance(error, sr.WaitTimeoutError):
                return "I didn't hear anything. Press the microphone and try again."
            if isinstance(error, sr.UnknownValueError):
                return "I couldn't understand that. Please speak a little more clearly."
            if isinstance(error, sr.RequestError):
                return "The speech service is unavailable. Check your internet connection."
            if isinstance(error, OSError):
                return "Microphone unavailable. Check the Windows input device and microphone permission."
        except ImportError:
            pass
        return f"Voice input failed: {error}"


class _SpeechWorker(QThread):
    """Run pyttsx3's external event loop outside the GUI thread."""

    failed = Signal(str)

    def __init__(self, text: str, parent=None) -> None:
        super().__init__(parent)
        self.text = text[:3000]

    def run(self) -> None:
        engine = None
        loop_started = False
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.startLoop(False)
            loop_started = True
            engine.say(self.text)
            while engine.isBusy() and not self.isInterruptionRequested():
                engine.iterate()
                self.msleep(10)
            if self.isInterruptionRequested():
                engine.stop()
        except Exception as exc:  # noqa: BLE001 - TTS backends expose different driver exceptions.
            self.failed.emit(f"Speech output is unavailable: {exc}")
        finally:
            if engine is not None and loop_started:
                try:
                    engine.endLoop()
                except Exception:  # noqa: BLE001 - ignore cleanup errors after speech has stopped.
                    logging.getLogger(__name__).debug(
                        "Ignoring text-to-speech event-loop cleanup error", exc_info=True
                    )


class SpeechOutput(QObject):
    """Non-blocking system text-to-speech with cooperative cancellation."""

    failed = Signal(str)
    finished = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: _SpeechWorker | None = None

    def speak(self, text: str) -> None:
        if not text.strip():
            return
        self.stop()
        if self._worker is not None and self._worker.isRunning():
            self._worker.wait(500)
        worker = _SpeechWorker(text)
        worker.failed.connect(self.failed.emit)
        worker.finished.connect(self._on_worker_finished)
        self._worker = worker
        worker.start()

    def _on_worker_finished(self) -> None:
        worker = self.sender()
        if worker is self._worker:
            self._worker = None
        self.finished.emit()

    def stop(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.requestInterruption()

    def wait(self, milliseconds: int = 1500) -> bool:
        if self._worker is None or not self._worker.isRunning():
            return True
        return self._worker.wait(milliseconds)
