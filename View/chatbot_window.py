import sys
from queue import Empty, Queue
from threading import Thread

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class ChatbotWindow(QWidget):
    def __init__(self, parent, send_message):
        super().__init__(parent)
        self.send_message = send_message
        self.setWindowTitle("Chatbot")
        self._replies = Queue()
        self._reply_timer = QTimer(self)
        self._reply_timer.setInterval(50)
        self._reply_timer.timeout.connect(self._receive_reply)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        heading = QLabel("Chatbot")
        font = heading.font()
        font.setBold(True)
        heading.setFont(font)
        layout.addWidget(heading)

        self.transcript = QPlainTextEdit()
        self.transcript.setAccessibleName("Conversation")
        self.transcript.setReadOnly(True)
        layout.addWidget(self.transcript, 1)

        composer = QHBoxLayout()
        self.message = QLineEdit()
        self.message.returnPressed.connect(self.send)
        label = QLabel("&Message")
        label.setBuddy(self.message)
        composer.addWidget(label)
        composer.addWidget(self.message, 1)
        self.send_button = QPushButton("Send")
        self.send_button.clicked.connect(self.send)
        composer.addWidget(self.send_button)
        layout.addLayout(composer)

        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def send(self):
        message = self.message.text().strip()
        if self._reply_timer.isActive() or not message:
            return

        self._append_message("You", message)
        self.message.clear()
        self.send_button.setEnabled(False)
        self.status.setText("Waiting for a reply…")

        Thread(
            target=self._request_reply,
            args=(self.send_message, message, self._replies),
            daemon=True,
        ).start()
        self._reply_timer.start()

    @staticmethod
    def _request_reply(send_message, message, replies):
        try:
            reply = send_message(message)
            if not isinstance(reply, str) or not reply.strip():
                reply = None
        except Exception:
            reply = None
        replies.put((message, reply))

    def _receive_reply(self):
        try:
            message, reply = self._replies.get_nowait()
        except Empty:
            return

        self._reply_timer.stop()
        self.send_button.setEnabled(True)
        if reply is None:
            if not self.message.text():
                self.message.setText(message)
            self.status.setText("Could not get a reply. Try sending your message again.")
            return

        self._append_message("Assistant", reply)
        self.status.clear()

    def _append_message(self, speaker, message):
        self.transcript.appendPlainText(f"{speaker}: {message}\n")
        self.transcript.moveCursor(QTextCursor.MoveOperation.End)


if __name__ == "__main__":
    def demo_reply(message):
        question = message.casefold()
        if "balance" in question or "transaction" in question or "statistics" in question:
            return "Open Statistics to see balances and transaction counts by city."
        if "role" in question or "user" in question:
            return "Open Users to see the username and role for each account."
        if "hi" in question or "how are you" in question:
            return "THE BOT GOT RAGEBAITED, PLS QUIT"
        return "This demo can help you find statistics or user roles. Try asking about balances."

    app = QApplication(sys.argv)
    window = ChatbotWindow(None, demo_reply)
    window.setWindowTitle("CRM Banking System - Chatbot (Demo)")
    window.resize(620, 420)
    window.show()
    sys.exit(app.exec())
