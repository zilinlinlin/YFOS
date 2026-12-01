from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QSpinBox, QDoubleSpinBox, QGroupBox,
    QFormLayout, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QAbstractItemView, QHeaderView, QMessageBox
)
from PyQt6.QtCore import Qt, pyqtSignal
import sys


def money(value):
    sign = "-" if value < 0 else ""
    return f"{sign}£{abs(value):,.2f}"


class AdminWindow(QWidget):
    """Admin Tools: apply monthly interest (spec Part 6) and generate fake data (Part 8).

    Like the other windows it only displays things. Whoever creates it passes in:

      apply_interest(rate_percent)
          -> (success, message, changes) where changes is a list of dicts with
             customer_id, name, old_balance, interest, new_balance
      generate_customers(count, transactions_each) -> (success, message)
      generate_transactions(count)                 -> (success, message)

    After any change it emits data_changed, so the main window can refresh the
    other tabs.
    """

    data_changed = pyqtSignal()

    def __init__(self, apply_interest, generate_customers, generate_transactions):
        super().__init__()
        self.apply_interest = apply_interest
        self.generate_customers = generate_customers
        self.generate_transactions = generate_transactions
        self.setWindowTitle("CRM Banking System - Admin Tools")
        self.resize(800, 600)

        # --- monthly interest ---
        self.rate_input = QDoubleSpinBox()
        self.rate_input.setRange(0.01, 100)
        self.rate_input.setDecimals(2)
        self.rate_input.setSuffix(" %")
        self.rate_input.setValue(36)  # the spec's example: -100 becomes -136

        self.interest_button = QPushButton("Apply monthly interest")
        self.interest_button.clicked.connect(self.on_apply_interest)

        interest_form = QFormLayout()
        interest_form.addRow("Monthly interest rate:", self.rate_input)

        explanation = QLabel("Adds interest to every customer whose balance is negative. "
                             "Run it once per month.")
        explanation.setWordWrap(True)

        self.interest_table = QTableWidget(0, 5)
        self.interest_table.setHorizontalHeaderLabels(
            ["Customer ID", "Name", "Old balance", "Interest", "New balance"])
        self.interest_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.interest_table.verticalHeader().setVisible(False)
        self.interest_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        interest_box = QGroupBox("Monthly interest")
        interest_layout = QVBoxLayout()
        interest_layout.addWidget(explanation)
        interest_layout.addLayout(interest_form)
        interest_layout.addWidget(self.interest_button)
        interest_layout.addWidget(self.interest_table)
        interest_box.setLayout(interest_layout)

        # --- fake data ---
        self.customer_count = QSpinBox()
        self.customer_count.setRange(1, 500)
        self.customer_count.setValue(5)

        self.transactions_each = QSpinBox()
        self.transactions_each.setRange(0, 100)
        self.transactions_each.setValue(10)

        self.customers_button = QPushButton("Generate customers")
        self.customers_button.clicked.connect(self.on_generate_customers)

        self.transaction_count = QSpinBox()
        self.transaction_count.setRange(1, 5000)
        self.transaction_count.setValue(20)

        self.transactions_button = QPushButton("Generate transactions")
        self.transactions_button.clicked.connect(self.on_generate_transactions)

        fake_form = QFormLayout()
        fake_form.addRow("New customers:", self.customer_count)
        fake_form.addRow("Transactions per new customer:", self.transactions_each)
        fake_form.addRow("", self.customers_button)
        fake_form.addRow("Transactions on existing cards:", self.transaction_count)
        fake_form.addRow("", self.transactions_button)

        fake_box = QGroupBox("Fake data generator")
        fake_box.setLayout(fake_form)

        # --- messages ---
        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)

        top = QHBoxLayout()
        top.addWidget(interest_box, stretch=3)
        top.addWidget(fake_box, stretch=2)

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(self.message_label)
        self.setLayout(layout)

    # ---------- interest ----------

    def on_apply_interest(self):
        rate = self.rate_input.value()
        if not self.confirm(f"Apply {rate:g}% interest to every customer with a negative "
                            f"balance?\n\nThis changes their balances."):
            return

        success, message, changes = self.apply_interest(rate)
        self.show_message(message, success)
        if not success:
            return

        self.interest_table.setRowCount(len(changes))
        for row, change in enumerate(changes):
            cells = [change["customer_id"], change["name"], money(change["old_balance"]),
                     money(change["interest"]), money(change["new_balance"])]
            for col, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if col >= 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.interest_table.setItem(row, col, item)

        if changes:
            self.data_changed.emit()

    def confirm(self, question):
        answer = QMessageBox.question(self, "Please confirm", question)
        return answer == QMessageBox.StandardButton.Yes

    # ---------- fake data ----------

    def on_generate_customers(self):
        success, message = self.generate_customers(self.customer_count.value(),
                                                   self.transactions_each.value())
        self.after_generate(success, message)

    def on_generate_transactions(self):
        success, message = self.generate_transactions(self.transaction_count.value())
        self.after_generate(success, message)

    def after_generate(self, success, message):
        self.show_message(message, success)
        if success:
            self.data_changed.emit()

    def show_message(self, text, ok):
        self.message_label.setStyleSheet("color: green;" if ok else "color: red;")
        self.message_label.setText(text)


if __name__ == "__main__":
    # Run this file on its own to preview the window with fake functions.
    def fake_interest(rate):
        changes = [{"customer_id": "CUST001", "name": "Alex Smith", "old_balance": -100,
                    "interest": 100 * rate / 100, "new_balance": -100 - 100 * rate / 100}]
        return True, f"Applied {rate:g}% interest to 1 customer.", changes

    app = QApplication(sys.argv)
    window = AdminWindow(fake_interest,
                         lambda n, each: (True, f"Added {n} customers."),
                         lambda n: (True, f"Added {n} transactions."))
    window.show()
    sys.exit(app.exec())
