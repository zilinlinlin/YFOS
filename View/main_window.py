"""Main application window: login first, then a different set of tabs per role.

Run from the YFOS folder with either:
    python -m View.main_window
    python View\\main_window.py
"""

import os
import sys

# Lets "python View\main_window.py" find the View package as well as "python -m".
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QStackedWidget, QTabWidget, QWidget, QLabel,
    QPushButton, QHBoxLayout, QVBoxLayout
)

from View.login_window import LoginWindow
from View.customer_window import CustomerWindow
from View.transaction_window import TransactionWindow
from View.statistics_window import StatisticsWindow
from View.user_window import UserWindow
from View.chatbot_window import ChatbotWindow
from View.admin_window import AdminWindow
from View.predictions_window import PredictionsWindow
from View.view_client import DemoClient, DEMO_LOGINS

# Which tabs each role sees (spec Part 3: "different menus shown for each role")
TABS_FOR_ROLE = {
    "Admin":        ["Customers", "Transactions", "Statistics", "Predictions", "Users",
                     "Admin Tools", "Chatbot"],
    "CityDirector": ["Customers", "Transactions", "Statistics", "Predictions", "Chatbot"],
    "Manager":      ["Customers", "Transactions", "Statistics", "Predictions", "Chatbot"],
    "Customer":     ["My Details", "My Transactions", "Chatbot"],
}


class MainWindow(QMainWindow):
    def __init__(self, client):
        super().__init__()
        self.client = client
        self.setWindowTitle("CRM Banking System")
        self.resize(1100, 700)

        # Page 0 = login, page 1 = the tabs for the logged-in user
        self.pages = QStackedWidget()
        self.setCentralWidget(self.pages)

        self.login_window = LoginWindow(self.client.authenticate)
        self.login_window.login_successful.connect(self.show_dashboard)
        self.pages.addWidget(self.wrap_login(self.login_window))

        self.dashboard = QWidget()
        self.pages.addWidget(self.dashboard)

        self.pages.setCurrentIndex(0)

    def wrap_login(self, login_window):
        """Login form centred on the page, with the demo accounts listed below it."""
        hint_lines = ["Demo accounts (until the Controller is connected):"]
        hint_lines += [f"   {user} / {password}   ({role})" for user, password, role in DEMO_LOGINS]
        hint = QLabel("\n".join(hint_lines))
        hint.setStyleSheet("color: grey;")

        column = QVBoxLayout()
        column.addStretch()
        column.addWidget(login_window)
        column.addWidget(hint)
        column.addStretch()

        row = QHBoxLayout()
        row.addStretch()
        row.addLayout(column)
        row.addStretch()

        page = QWidget()
        page.setLayout(row)
        return page

    # ---------- after login ----------

    def show_dashboard(self, username, role):
        # Build a fresh dashboard every login, so nothing leaks between users
        old = self.dashboard
        self.dashboard = self.build_dashboard(username, role)
        self.pages.insertWidget(1, self.dashboard)
        self.pages.removeWidget(old)
        old.deleteLater()

        self.pages.setCurrentWidget(self.dashboard)
        self.setWindowTitle(f"CRM Banking System - {username} ({role})")

    def build_dashboard(self, username, role):
        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel(f"Logged in as <b>{username}</b> ({role})"))
        top_bar.addStretch()
        logout_button = QPushButton("Log out")
        logout_button.clicked.connect(self.logout)
        top_bar.addWidget(logout_button)

        self.tabs = QTabWidget()
        for tab_name in TABS_FOR_ROLE.get(role, []):
            self.tabs.addTab(self.make_tab(tab_name), tab_name)

        layout = QVBoxLayout()
        layout.addLayout(top_bar)
        layout.addWidget(self.tabs)

        page = QWidget()
        page.setLayout(layout)
        return page

    def make_tab(self, tab_name):
        client = self.client
        if tab_name in ("Customers", "My Details"):
            return CustomerWindow(client.get_customers, client.update_customer,
                                  client.can_edit_customer)
        if tab_name in ("Transactions", "My Transactions"):
            return TransactionWindow(
                client.get_transactions,
                get_customers=client.get_customers,
                get_invoices_for_customer=getattr(client, "get_invoices_for_customer", None),
            )
        if tab_name == "Statistics":
            return StatisticsWindow(None, client.get_statistics)
        if tab_name == "Predictions":
            return PredictionsWindow(client.get_predictions)
        if tab_name == "Users":
            return UserWindow(None, client.list_users)
        if tab_name == "Chatbot":
            return ChatbotWindow(None, client.send_chat_message)
        if tab_name == "Admin Tools":
            admin = AdminWindow(client.apply_monthly_interest, client.generate_fake_customers,
                                client.generate_fake_transactions)
            admin.data_changed.connect(self.refresh_all_tabs)
            return admin
        raise ValueError(f"Unknown tab: {tab_name}")

    def refresh_all_tabs(self):
        """Reload every tab after the data changes (e.g. interest applied)."""
        # Each window names its reload method differently
        for i in range(self.tabs.count()):
            tab = self.tabs.widget(i)
            for method in ("load_customers", "load_transactions", "refresh"):
                if hasattr(tab, method):
                    getattr(tab, method)()
                    break

    def logout(self):
        self.client.logout()
        self.login_window.password_input.clear()
        self.login_window.message_label.setText("")
        self.pages.setCurrentIndex(0)
        self.setWindowTitle("CRM Banking System")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    # When the Controller is ready, swap DemoClient() for the real client here.
    window = MainWindow(DemoClient())
    window.show()
    sys.exit(app.exec())
