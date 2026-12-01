import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QApplication,
    QAbstractItemView,
    QGroupBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class StatisticsWindow(QWidget):
    def __init__(self, parent, get_statistics):
        super().__init__(parent)
        self.get_statistics = get_statistics
        self.setWindowTitle("Statistics")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        toolbar = QHBoxLayout()
        heading = QLabel("Statistics")
        font = heading.font()
        font.setBold(True)
        heading.setFont(font)
        toolbar.addWidget(heading)
        toolbar.addStretch()
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh)
        toolbar.addWidget(refresh_button)
        layout.addLayout(toolbar)

        tables = QHBoxLayout()
        city_panel, self.city_table = self._make_table(
            "By city", ["City", "Transactions", "Balance"]
        )
        type_panel, self.type_table = self._make_table(
            "By transaction type", ["Type", "Transactions"]
        )
        tables.addWidget(city_panel, 3)
        tables.addWidget(type_panel, 2)
        layout.addLayout(tables, 1)

        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.refresh()

    def _make_table(self, title, columns):
        panel = QGroupBox(title)
        layout = QVBoxLayout(panel)
        table = QTableWidget(0, len(columns))
        table.setAccessibleName(title)
        table.setHorizontalHeaderLabels(columns)
        table.verticalHeader().hide()
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)

        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table)
        return panel, table

    def refresh(self):
        """Request fresh statistics and update both tables together."""
        try:
            statistics = self.get_statistics()
            counts = statistics["transactions_per_city"]
            balances = statistics["balance_per_city"]
            transaction_types = statistics["transactions_by_type"]

            city_rows = []
            for city in sorted(counts.keys() | balances.keys(), key=str.casefold):
                count = f"{counts[city]:,}" if city in counts else "—"
                balance = balances.get(city)
                amount = "—"
                if balance is not None:
                    sign = "-" if balance < 0 else ""
                    amount = f"{sign}£{abs(balance):,.2f}"
                city_rows.append((city, count, amount))

            type_rows = [
                (name, f"{transaction_types[name]:,}")
                for name in sorted(transaction_types, key=str.casefold)
            ]
        except Exception:
            self.status.setText("Could not load statistics. Try Refresh again.")
            return

        for table, rows in ((self.city_table, city_rows), (self.type_table, type_rows)):
            table.setRowCount(len(rows))
            for row_index, row in enumerate(rows):
                for column_index, text in enumerate(row):
                    item = QTableWidgetItem(text)
                    if column_index > 0:
                        item.setTextAlignment(
                            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
                        )
                    table.setItem(row_index, column_index, item)

        self.status.setText("" if city_rows or type_rows else "No statistics available.")


if __name__ == "__main__":
    def demo_statistics():
        return {
            "transactions_per_city": {"London": 120, "Manchester": 95, "Birmingham": 73},
            "balance_per_city": {"London": 15000, "Manchester": 12000, "Birmingham": -73},
            "transactions_by_type": {
                "Shopping": 110,
                "Transfer": 78,
                "Withdrawal": 52,
                "Deposit": 48,
            },
        }

    app = QApplication(sys.argv)
    window = StatisticsWindow(None, demo_statistics)
    window.setWindowTitle("CRM Banking System - Statistics")
    window.resize(800, 420)
    window.show()
    sys.exit(app.exec())
