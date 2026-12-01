from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QPushButton, QCheckBox, QSpinBox, QGroupBox,
    QTableWidget, QTableWidgetItem, QAbstractItemView, QHeaderView,
    QVBoxLayout, QHBoxLayout
)
from PyQt6.QtCore import Qt
import sys

# Fraud probability (%) treated as high risk: shown by default and coloured red
HIGH_RISK = 20


def money(value):
    sign = "-" if value < 0 else ""
    return f"{sign}£{abs(value):,.2f}"


class SortItem(QTableWidgetItem):
    """Cell that shows formatted text but sorts by a number."""

    def __init__(self, text, number):
        super().__init__(text)
        self.number = number
        self.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)

    def __lt__(self, other):
        if isinstance(other, SortItem):
            return self.number < other.number
        return super().__lt__(other)


def make_table(headings):
    table = QTableWidget(0, len(headings))
    table.setHorizontalHeaderLabels(headings)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    table.verticalHeader().setVisible(False)
    table.setSortingEnabled(True)
    return table


class PredictionsWindow(QWidget):
    """AI predictions screen (spec "Advanced AI Section"):

      Prediction 1 - will each customer have a negative balance next month? (Yes/No)
      Prediction 2 - how many customers will have a negative balance next month?
      Prediction 3 - probability (0-100%) that each invoice is fraudulent

    It only displays results. Whoever creates it passes in one function:

      get_predictions() -> dict with "method", "customers", "negative_next_month"
                           and "transactions" (see DemoClient.get_predictions)
    """

    def __init__(self, get_predictions):
        super().__init__()
        self.get_predictions = get_predictions
        self.setWindowTitle("CRM Banking System - Predictions")
        self.resize(950, 700)

        # --- top bar ---
        self.method_label = QLabel("")
        self.method_label.setStyleSheet("color: grey;")
        self.method_label.setWordWrap(True)
        refresh_button = QPushButton("Refresh")
        refresh_button.clicked.connect(self.refresh)

        top = QHBoxLayout()
        top.addWidget(self.method_label, stretch=1)
        top.addWidget(refresh_button)

        # --- prediction 2: the headline number ---
        self.summary_label = QLabel("")
        self.summary_label.setStyleSheet("font-size: 18px; font-weight: bold;")

        # --- prediction 1: per customer ---
        self.only_negative = QCheckBox("Only show customers predicted negative")
        self.only_negative.toggled.connect(self.filter_customers)

        self.customer_table = make_table(["Customer ID", "Name", "City", "Current balance",
                                          "Predicted balance", "Negative next month?"])

        customer_box = QGroupBox("Negative balance next month")
        customer_layout = QVBoxLayout()
        customer_layout.addWidget(self.only_negative)
        customer_layout.addWidget(self.customer_table)
        customer_box.setLayout(customer_layout)

        # --- prediction 3: fraud risk per invoice ---
        self.min_risk = QSpinBox()
        self.min_risk.setRange(0, 100)
        self.min_risk.setSuffix(" %")
        self.min_risk.setValue(HIGH_RISK)  # fraud is rare, so 20%+ is high
        self.min_risk.valueChanged.connect(self.filter_transactions)
        self.fraud_count_label = QLabel("")

        risk_row = QHBoxLayout()
        risk_row.addWidget(QLabel("Show fraud risk of at least:"))
        risk_row.addWidget(self.min_risk)
        risk_row.addStretch()
        risk_row.addWidget(self.fraud_count_label)

        self.fraud_table = make_table(["Transaction ID", "Card Number", "Amount", "Type",
                                       "Already flagged", "Fraud probability"])

        fraud_box = QGroupBox("Fraud risk")
        fraud_layout = QVBoxLayout()
        fraud_layout.addLayout(risk_row)
        fraud_layout.addWidget(self.fraud_table)
        fraud_box.setLayout(fraud_layout)

        self.message_label = QLabel("")
        self.message_label.setStyleSheet("color: red;")

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(self.summary_label)
        layout.addWidget(customer_box, stretch=1)
        layout.addWidget(fraud_box, stretch=1)
        layout.addWidget(self.message_label)
        self.setLayout(layout)

        self.refresh()

    # ---------- loading ----------

    def refresh(self):
        try:
            predictions = self.get_predictions()
            customers = predictions["customers"]
            transactions = predictions["transactions"]
            negative = predictions["negative_next_month"]
        except Exception:
            self.message_label.setText("Could not load predictions. Try Refresh again.")
            return
        self.message_label.setText("")

        self.method_label.setText("Method: " + predictions.get("method", "unknown"))
        self.summary_label.setText(
            f"{negative} of {len(customers)} customers are predicted to have a "
            f"negative balance next month")

        self.fill_customers(customers)
        self.fill_transactions(transactions)

    def fill_customers(self, customers):
        table = self.customer_table
        table.setSortingEnabled(False)
        table.setRowCount(len(customers))
        for row, c in enumerate(customers):
            answer = QTableWidgetItem("Yes" if c["will_be_negative"] else "No")
            answer.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            if c["will_be_negative"]:
                answer.setForeground(Qt.GlobalColor.red)
            cells = [
                QTableWidgetItem(str(c["customer_id"])),
                QTableWidgetItem(c["name"]),
                QTableWidgetItem(c["city"]),
                SortItem(money(c["balance"]), c["balance"]),
                SortItem(money(c["predicted_balance"]), c["predicted_balance"]),
                answer,
            ]
            for col, item in enumerate(cells):
                table.setItem(row, col, item)
        table.setSortingEnabled(True)
        self.filter_customers()

    def fill_transactions(self, transactions):
        table = self.fraud_table
        table.setSortingEnabled(False)
        table.setRowCount(len(transactions))
        for row, t in enumerate(transactions):
            probability = t["fraud_probability"]
            risk = SortItem(f"{probability:.1f}%", probability)
            if probability >= HIGH_RISK:
                risk.setForeground(Qt.GlobalColor.red)
            cells = [
                QTableWidgetItem(str(t["transaction_id"])),
                QTableWidgetItem(str(t["card_id"])),
                SortItem(money(t["amount"]), t["amount"]),
                QTableWidgetItem(t["transaction_type"]),
                QTableWidgetItem("Yes" if t["fraud_flag"] else "No"),
                risk,
            ]
            for col, item in enumerate(cells):
                table.setItem(row, col, item)
        table.setSortingEnabled(True)
        table.sortItems(5, Qt.SortOrder.DescendingOrder)  # riskiest first
        self.filter_transactions()

    # ---------- filters ----------

    def filter_customers(self):
        only_negative = self.only_negative.isChecked()
        for row in range(self.customer_table.rowCount()):
            is_negative = self.customer_table.item(row, 5).text() == "Yes"
            self.customer_table.setRowHidden(row, only_negative and not is_negative)

    def filter_transactions(self):
        minimum = self.min_risk.value()
        shown = 0
        for row in range(self.fraud_table.rowCount()):
            hide = self.fraud_table.item(row, 5).number < minimum
            self.fraud_table.setRowHidden(row, hide)
            shown += not hide
        self.fraud_count_label.setText(
            f"Showing {shown} of {self.fraud_table.rowCount()} transactions")


if __name__ == "__main__":
    # Run this file on its own to preview the window with fake results.
    def fake_predictions():
        return {
            "method": "Fake data for previewing the window",
            "customers": [
                {"customer_id": "CUST001", "name": "Alex Smith", "city": "London",
                 "balance": -100, "predicted_balance": -250, "will_be_negative": True},
                {"customer_id": "CUST002", "name": "Jordan Jones", "city": "Leeds",
                 "balance": 300, "predicted_balance": 420, "will_be_negative": False},
            ],
            "negative_next_month": 1,
            "transactions": [
                {"transaction_id": "INV00001", "card_id": "4000000000000001", "amount": 480,
                 "transaction_type": "Transfer", "fraud_flag": False, "fraud_probability": 67.0},
                {"transaction_id": "INV00002", "card_id": "4000000000000002", "amount": 20,
                 "transaction_type": "Shopping", "fraud_flag": False, "fraud_probability": 4.2},
            ],
        }

    app = QApplication(sys.argv)
    window = PredictionsWindow(fake_predictions)
    window.show()
    sys.exit(app.exec())
