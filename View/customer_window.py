from PyQt6.QtWidgets import (
    QApplication, QWidget, QLabel, QLineEdit, QPushButton, QTableWidget,
    QTableWidgetItem, QAbstractItemView, QHeaderView, QVBoxLayout, QHBoxLayout,
    QFormLayout, QGroupBox
)
from PyQt6.QtCore import Qt
import sys

# Columns shown in the table, in order: (key in the customer dict, heading)
COLUMNS = [
    ("customer_id", "ID"),
    ("name", "Name"),
    ("surname", "Surname"),
    ("city", "City"),
    ("email", "Email"),
    ("phone", "Phone"),
    ("balance", "Balance"),
]

# Fields the user is allowed to change. customer_id is NOT here - it never changes.
EDITABLE_FIELDS = [
    ("name", "Name:"),
    ("surname", "Surname:"),
    ("city", "City:"),
    ("email", "Email:"),
    ("phone", "Phone:"),
    ("password", "Password:"),
]


class BalanceItem(QTableWidgetItem):
    """Shows a balance as money but sorts it as a number (-£50 before £20)."""

    def __init__(self, value):
        sign = "-" if value < 0 else ""
        super().__init__(f"{sign}£{abs(value):,.2f}")
        self.value = value
        self.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        if value < 0:
            self.setForeground(Qt.GlobalColor.red)

    def __lt__(self, other):
        if isinstance(other, BalanceItem):
            return self.value < other.value
        return super().__lt__(other)


class CustomerWindow(QWidget):
    """Customer management screen: a table of customers plus an edit form.

    Like LoginWindow, this only displays data. It never changes data itself.
    Whoever creates the window passes in three functions (normally calls to
    the Controller):

      get_customers()                  -> list of dicts with the keys in COLUMNS
                                          (+ "password")
      update_customer(customer_id, d)  -> (True, "message") or (False, "error")
                                          d is a dict of the EDITABLE_FIELDS
      can_edit(customer)               -> True if the logged-in user may edit
                                          this customer (role rules). Optional:
                                          defaults to "everyone can edit".

    The Controller must still check permissions itself - can_edit only decides
    whether the form is unlocked on screen.
    """

    def __init__(self, get_customers, update_customer, can_edit=None):
        super().__init__()
        self.get_customers = get_customers
        self.update_customer = update_customer
        self.can_edit = can_edit if can_edit is not None else (lambda customer: True)

        self.customers = []
        self.selected_customer = None

        self.setWindowTitle("CRM Banking System - Customers")
        self.resize(900, 600)

        # --- table of customers ---
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([heading for _, heading in COLUMNS])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setSortingEnabled(True)
        self.table.itemSelectionChanged.connect(self.on_row_selected)

        self.refresh_button = QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.load_customers)

        # --- edit form ---
        self.id_label = QLabel("-")  # shown, but not editable
        self.inputs = {}
        form = QFormLayout()
        form.addRow("Customer ID:", self.id_label)
        for key, label in EDITABLE_FIELDS:
            line_edit = QLineEdit()
            if key == "password":
                line_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.inputs[key] = line_edit
            form.addRow(label, line_edit)

        self.save_button = QPushButton("Save changes")
        self.save_button.clicked.connect(self.save_changes)

        self.message_label = QLabel("")
        self.message_label.setWordWrap(True)

        form_box = QGroupBox("Customer details")
        form_layout = QVBoxLayout()
        form_layout.addLayout(form)
        form_layout.addWidget(self.save_button)
        form_layout.addWidget(self.message_label)
        form_layout.addStretch()
        form_box.setLayout(form_layout)
        form_box.setFixedWidth(320)

        # --- overall layout: table on the left, form on the right ---
        left = QVBoxLayout()
        left.addWidget(self.table)
        left.addWidget(self.refresh_button)

        layout = QHBoxLayout()
        layout.addLayout(left)
        layout.addWidget(form_box)
        self.setLayout(layout)

        self.set_form_enabled(False)
        self.load_customers()

    # ---------- loading / displaying ----------

    def load_customers(self):
        self.customers = self.get_customers()

        self.table.setSortingEnabled(False)  # stops rows jumping while filling
        self.table.setRowCount(len(self.customers))
        for row, customer in enumerate(self.customers):
            for col, (key, _) in enumerate(COLUMNS):
                value = customer.get(key, "")
                if key == "balance" and value != "":
                    item = BalanceItem(float(value))
                else:
                    item = QTableWidgetItem(str(value))
                # remember which customer this row is, even after sorting
                item.setData(Qt.ItemDataRole.UserRole, customer["customer_id"])
                self.table.setItem(row, col, item)
        self.table.setSortingEnabled(True)

        self.clear_form()

    def on_row_selected(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self.clear_form()
            return

        customer_id = self.table.item(rows[0].row(), 0).data(Qt.ItemDataRole.UserRole)
        customer = self.find_customer(customer_id)
        if customer is None:
            return

        self.selected_customer = customer
        self.id_label.setText(str(customer["customer_id"]))
        for key, line_edit in self.inputs.items():
            line_edit.setText(str(customer.get(key, "")))

        if self.can_edit(customer):
            self.set_form_enabled(True)
            self.show_message("", ok=True)
        else:
            self.set_form_enabled(False)
            self.show_message("You can view this customer but not edit them.", ok=False)

    def find_customer(self, customer_id):
        for customer in self.customers:
            if customer["customer_id"] == customer_id:
                return customer
        return None

    def clear_form(self):
        self.selected_customer = None
        self.id_label.setText("-")
        for line_edit in self.inputs.values():
            line_edit.clear()
        self.set_form_enabled(False)

    def set_form_enabled(self, enabled):
        for line_edit in self.inputs.values():
            line_edit.setReadOnly(not enabled)
        self.save_button.setEnabled(enabled)

    def show_message(self, text, ok):
        self.message_label.setStyleSheet("color: green;" if ok else "color: red;")
        self.message_label.setText(text)

    # ---------- saving ----------

    def save_changes(self):
        if self.selected_customer is None:
            return

        new_details = {key: line_edit.text().strip() for key, line_edit in self.inputs.items()}

        empty = [label.rstrip(":") for key, label in EDITABLE_FIELDS if not new_details[key]]
        if empty:
            self.show_message("Please fill in: " + ", ".join(empty), ok=False)
            return

        customer_id = self.selected_customer["customer_id"]
        success, message = self.update_customer(customer_id, new_details)
        if not success:
            self.show_message(message, ok=False)
            return

        # reload from the Controller so the table shows what was actually saved
        self.load_customers()
        self.select_customer(customer_id)
        self.show_message(message, ok=True)

    def select_customer(self, customer_id):
        for row in range(self.table.rowCount()):
            if self.table.item(row, 0).data(Qt.ItemDataRole.UserRole) == customer_id:
                self.table.selectRow(row)
                return


if __name__ == "__main__":
    # Run this file on its own to preview the window with fake data.
    # Replace these fake functions with Controller calls once the messages are agreed.
    fake_customers = [
        {"customer_id": 1, "name": "Alice", "surname": "Smith", "city": "London",
         "email": "alice@example.com", "phone": "07700900001", "password": "pass1"},
        {"customer_id": 2, "name": "Bob", "surname": "Jones", "city": "Manchester",
         "email": "bob@example.com", "phone": "07700900002", "password": "pass2"},
        {"customer_id": 3, "name": "Chloe", "surname": "Brown", "city": "Birmingham",
         "email": "chloe@example.com", "phone": "07700900003", "password": "pass3"},
    ]

    def fake_get_customers():
        return [dict(c) for c in fake_customers]

    def fake_update_customer(customer_id, new_details):
        for c in fake_customers:
            if c["customer_id"] == customer_id:
                c.update(new_details)
                return True, "Customer updated."
        return False, "Customer not found."

    # e.g. a London City Director may only edit London customers
    def fake_can_edit(customer):
        return customer["city"] == "London"

    app = QApplication(sys.argv)
    window = CustomerWindow(fake_get_customers, fake_update_customer, fake_can_edit)
    window.show()
    sys.exit(app.exec())
