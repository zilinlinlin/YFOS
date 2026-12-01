from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QFormLayout
)
from PyQt6.QtCore import Qt, pyqtSignal
import sys


class LoginWindow(QWidget):
    """Login screen. Only displays the form and reports what the user typed.

    It does NOT check passwords itself - that is the Controller's job.
    Whoever creates this window passes in `authenticate`, a function that takes
    (username, password) and returns the user's role (e.g. "Admin") or None.
    """

    # Emitted after a successful login: (username, role)
    login_successful = pyqtSignal(str, str)

    def __init__(self, authenticate):
        super().__init__()
        self.authenticate = authenticate

        self.setWindowTitle("CRM Banking System - Login")
        self.resize(400, 300)

        # --- widgets ---
        title = QLabel("Login")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 30px; font-weight: bold;")

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.login_button = QPushButton("Log in")
        self.login_button.clicked.connect(self.handle_login)
        # pressing Enter in the password box also logs in
        self.password_input.returnPressed.connect(self.handle_login)

        self.message_label = QLabel("")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.message_label.setStyleSheet("color: red;")

        # --- layout ---
        form = QFormLayout()
        form.addRow("Username:", self.username_input)
        form.addRow("Password:", self.password_input)

        layout = QVBoxLayout()
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(self.login_button)
        layout.addWidget(self.message_label)
        layout.addStretch()
        self.setLayout(layout)

    def handle_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not username or not password:
            self.show_error("Please enter a username and password.")
            return

        role = self.authenticate(username, password)
        if role is None:
            self.show_error("Invalid username or password.")
            self.password_input.clear()
            return

        self.message_label.setText("")
        self.login_successful.emit(username, role)

    def show_error(self, message):
        self.message_label.setText(message)


if __name__ == "__main__":
    # Run this file on its own to preview the window with a fake login check.
    # Replace fake_authenticate with a call to the Controller once view_client is ready.
    def fake_authenticate(username, password):
        fake_users = {"admin": ("admin123", "Admin"), "manager": ("manager123", "Manager")}
        if username in fake_users and fake_users[username][0] == password:
            return fake_users[username][1]
        return None

    app = QApplication(sys.argv)
    window = LoginWindow(fake_authenticate)
    window.login_successful.connect(lambda user, role: print(f"Logged in: {user} ({role})"))
    window.show()
    sys.exit(app.exec())
