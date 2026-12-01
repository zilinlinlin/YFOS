import sys

from PyQt6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class UserWindow(QWidget):
    def __init__(self, parent, list_users):
        super().__init__(parent)
        self.list_users = list_users
        self.setWindowTitle("Users")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        toolbar = QHBoxLayout()
        heading = QLabel("Users")
        font = heading.font()
        font.setBold(True)
        heading.setFont(font)
        toolbar.addWidget(heading)
        toolbar.addStretch()
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh)
        toolbar.addWidget(refresh_button)
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 2)
        self.table.setAccessibleName("Users")
        self.table.setHorizontalHeaderLabels(["Username", "Role"])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        layout.addWidget(self.table)

        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.refresh()

    def refresh(self):
        """Reload usernames and roles from the Controller."""
        try:
            rows = [(user["username"], str(user["role"])) for user in self.list_users()]
            rows.sort(key=lambda row: row[0].casefold())
        except Exception:
            self.status.setText("Could not load users. Try Refresh again.")
            return

        self.table.setRowCount(len(rows))
        for row_index, (username, role) in enumerate(rows):
            self.table.setItem(row_index, 0, QTableWidgetItem(username))
            self.table.setItem(row_index, 1, QTableWidgetItem(role))

        self.status.setText("" if rows else "No users to display.")


if __name__ == "__main__":
    def demo_users():
        return [
            {"username": "alex", "role": "Admin"},
            {"username": "morgan", "role": "City Director"},
            {"username": "casey", "role": "City Director"},
            {"username": "jordan", "role": "Manager"},
            {"username": "taylor", "role": "Manager"},
        ]

    app = QApplication(sys.argv)
    window = UserWindow(None, demo_users)
    window.setWindowTitle("CRM Banking System - Users (Demo)")
    window.resize(560, 360)
    window.show()
    sys.exit(app.exec())
