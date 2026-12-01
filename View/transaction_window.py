from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QComboBox, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QHeaderView, QVBoxLayout, QHBoxLayout
)
from PyQt6.QtCore import QSignalBlocker, Qt
import sys

# Columns shown in the table, in order: (key in the transaction dict, heading)
COLUMNS = [
    ("card_id", "Card Number"),
    ("transaction_id", "Transaction ID"),
    ("amount", "Amount"),
    ("amount_paid", "Amount Paid"),
    ("transaction_type", "Transaction Type"),
    ("fraud_flag", "Fraud Flag"),
]

MONEY_COLUMNS = {"amount", "amount_paid"}

ALL = "All"


class NumberItem(QTableWidgetItem):
    """Table cell that sorts by its number, not its text.

    A normal cell sorts "100.00" before "20.00" because it compares text.
    """

    def __init__(self, text, number):
        super().__init__(text)
        self.number = number

    def __lt__(self, other):
        if isinstance(other, NumberItem):
            return self.number < other.number
        return super().__lt__(other)


class TransactionWindow(QWidget):
    """Transactions screen: shows invoices with search, filters and sorting.

    It only displays data (the spec asks for no editing here). Whoever creates
    the window passes in one function, normally a call to the Controller:

      get_transactions() -> list of dicts with the keys in COLUMNS.
                            The Controller should only return the transactions
                            the logged-in user is allowed to see.

    To enable the Customer filter, pass get_customers() and
    get_invoices_for_customer(customer_id). The lookup can return a list
    of invoice dictionaries or the Model's invoice DataFrame.
    """

    def __init__(self, get_transactions, *, get_customers=None, get_invoices_for_customer=None):
        super().__init__()
        self.get_transactions = get_transactions
        self.get_customers = get_customers
        self.get_invoices_for_customer = get_invoices_for_customer
        self.transactions = []
        self.customer_filter = None
        self.load_error = ""

        self.setWindowTitle("CRM Banking System - Transactions")
        self.resize(950, 600)

        # --- search and filters ---
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search card number or transaction ID...")
        self.search_input.textChanged.connect(self.apply_filters)

        self.type_filter = QComboBox()
        self.type_filter.currentTextChanged.connect(self.apply_filters)

        self.fraud_filter = QComboBox()
        self.fraud_filter.addItems([ALL, "Fraud only", "Not fraud"])
        self.fraud_filter.currentTextChanged.connect(self.apply_filters)

        self.min_amount = QLineEdit()
        self.min_amount.setPlaceholderText("Min amount")
        self.min_amount.textChanged.connect(self.apply_filters)

        self.max_amount = QLineEdit()
        self.max_amount.setPlaceholderText("Max amount")
        self.max_amount.textChanged.connect(self.apply_filters)

        self.clear_button = QPushButton("Clear filters")
        self.clear_button.clicked.connect(self.clear_filters)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.load_transactions)

        filters = QHBoxLayout()
        filters.addWidget(self.search_input, stretch=2)
        filters.addWidget(QLabel("Type:"))
        filters.addWidget(self.type_filter)
        filters.addWidget(QLabel("Fraud:"))
        filters.addWidget(self.fraud_filter)
        filters.addWidget(self.min_amount)
        filters.addWidget(self.max_amount)
        filters.addWidget(self.clear_button)

        # --- table ---
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([heading for _, heading in COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setSortingEnabled(True)  # click a column heading to sort

        self.count_label = QLabel("")
        self.message_label = QLabel("")
        self.message_label.setStyleSheet("color: red;")

        bottom = QHBoxLayout()
        bottom.addWidget(self.count_label)
        bottom.addWidget(self.message_label, stretch=1)
        bottom.addWidget(self.refresh_button)

        layout = QVBoxLayout()
        if get_customers is not None and get_invoices_for_customer is not None:
            self.customer_filter = QComboBox()
            self.customer_filter.currentIndexChanged.connect(self.load_transactions)
            customer_label = QLabel("&Customer")
            customer_label.setBuddy(self.customer_filter)

            customer_row = QHBoxLayout()
            customer_row.addWidget(customer_label)
            customer_row.addWidget(self.customer_filter)
            customer_row.addStretch()
            layout.addLayout(customer_row)

        layout.addLayout(filters)
        layout.addWidget(self.table)
        layout.addLayout(bottom)
        self.setLayout(layout)

        self.load_transactions()

    # ---------- loading / displaying ----------

    def load_transactions(self):
        self.load_error = ""
        try:
            customer_id = None
            if self.customer_filter is not None:
                self.fill_customer_filter()
                customer_id = self.customer_filter.currentData()

            if customer_id is None:
                self.transactions = self.get_transactions()
            else:
                invoices = self.get_invoices_for_customer(customer_id)
                if hasattr(invoices, "to_dict"):
                    invoices = invoices.to_dict(orient="records")
                self.transactions = invoices
        except Exception:
            self.transactions = []
            self.load_error = "Could not load transactions. Try Refresh again."

        self.fill_type_filter()

        self.table.setSortingEnabled(False)  # stops rows jumping while filling
        self.table.setRowCount(len(self.transactions))
        for row, transaction in enumerate(self.transactions):
            for col, (key, _) in enumerate(COLUMNS):
                self.table.setItem(row, col, self.make_item(key, transaction.get(key, "")))
        self.table.setSortingEnabled(True)

        self.apply_filters()

    def make_item(self, key, value):
        if key in MONEY_COLUMNS:
            number = float(value)
            item = NumberItem(f"£{number:,.2f}", number)
            item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        elif key == "fraud_flag":
            is_fraud = bool(value)
            item = QTableWidgetItem("Yes" if is_fraud else "No")
            if is_fraud:
                item.setForeground(Qt.GlobalColor.red)
        elif key == "transaction_id" and str(value).isdigit():
            item = NumberItem(str(value), int(value))
        else:
            item = QTableWidgetItem(str(value))
        return item

    def fill_customer_filter(self):
        selected_id = self.customer_filter.currentData()
        options = []
        for customer in self.get_customers():
            customer_id = customer["customer_id"]
            label = f"{customer['name']} {customer['surname']} ({customer_id})"
            options.append((label, customer_id))
        options.sort(key=lambda option: option[0].casefold())

        with QSignalBlocker(self.customer_filter):
            self.customer_filter.clear()
            self.customer_filter.addItem("All customers")
            for label, customer_id in options:
                self.customer_filter.addItem(label, customer_id)
            self.customer_filter.setCurrentIndex(max(0, self.customer_filter.findData(selected_id)))

    def fill_type_filter(self):
        """Put every transaction type that appears in the data into the Type dropdown."""
        current = self.type_filter.currentText() or ALL
        types = sorted({str(t["transaction_type"]) for t in self.transactions})

        self.type_filter.blockSignals(True)  # don't re-filter on every addItem
        self.type_filter.clear()
        self.type_filter.addItems([ALL] + types)
        self.type_filter.setCurrentText(current if current in types else ALL)
        self.type_filter.blockSignals(False)

    # ---------- search / filter ----------

    def apply_filters(self):
        """Hide the rows that don't match the search box and filters."""
        search = self.search_input.text().strip().lower()
        wanted_type = self.type_filter.currentText()
        wanted_fraud = self.fraud_filter.currentText()

        min_amount = self.read_number(self.min_amount)
        max_amount = self.read_number(self.max_amount)
        if min_amount == "error" or max_amount == "error":
            self.message_label.setText("Min/max amount must be numbers.")
            return
        self.message_label.setText(self.load_error)

        card_col = self.column_of("card_id")
        id_col = self.column_of("transaction_id")
        amount_col = self.column_of("amount")
        type_col = self.column_of("transaction_type")
        fraud_col = self.column_of("fraud_flag")

        shown = 0
        for row in range(self.table.rowCount()):
            card = self.table.item(row, card_col).text().lower()
            transaction_id = self.table.item(row, id_col).text().lower()
            amount = self.table.item(row, amount_col).number
            transaction_type = self.table.item(row, type_col).text()
            fraud = self.table.item(row, fraud_col).text() == "Yes"

            matches = (
                (not search or search in card or search in transaction_id)
                and (wanted_type == ALL or transaction_type == wanted_type)
                and (wanted_fraud == ALL
                     or (wanted_fraud == "Fraud only" and fraud)
                     or (wanted_fraud == "Not fraud" and not fraud))
                and (min_amount is None or amount >= min_amount)
                and (max_amount is None or amount <= max_amount)
            )
            self.table.setRowHidden(row, not matches)
            if matches:
                shown += 1

        self.count_label.setText(f"Showing {shown} of {self.table.rowCount()} transactions")

    def read_number(self, line_edit):
        """Returns None if the box is empty, the number if valid, or "error"."""
        text = line_edit.text().strip().replace("£", "").replace(",", "")
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return "error"

    def column_of(self, key):
        return [k for k, _ in COLUMNS].index(key)

    def clear_filters(self):
        self.search_input.clear()
        self.type_filter.setCurrentText(ALL)
        self.fraud_filter.setCurrentText(ALL)
        self.min_amount.clear()
        self.max_amount.clear()
        if self.customer_filter is not None:
            self.customer_filter.setCurrentIndex(0)
        self.apply_filters()


if __name__ == "__main__":
    # Run this file on its own to preview the window with fake data.
    # Replace fake_get_transactions with a Controller call once the messages are agreed.
    import random

    random.seed(1)
    cards = ["4000123412341234", "4000555566667777", "4000999988887777"]
    types = ["Shopping", "Transfer", "Withdrawal", "Deposit"]
    fake_transactions = []
    for i in range(1, 31):
        amount = round(random.uniform(5, 2000), 2)
        fake_transactions.append({
            "transaction_id": i,
            "card_id": random.choice(cards),
            "amount": amount,
            "amount_paid": round(amount * random.choice([0, 0.5, 1]), 2),
            "transaction_type": random.choice(types),
            "fraud_flag": random.random() < 0.1,
        })

    app = QApplication(sys.argv)
    window = TransactionWindow(lambda: fake_transactions)
    window.show()
    sys.exit(app.exec())
