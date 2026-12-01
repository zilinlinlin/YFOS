import secrets

import pandas as pd

from .Card import Card
from .Customer import Customer
from .Invoice import Invoice
from .User import User


class Model:
    """Owns application data and supplies records to the view layer."""

    MAX_CARDS_PER_CUSTOMER = 3

    CUSTOMER_COLUMNS = [
        "customer_id", "name", "surname", "city", "email", "phone", "password"
    ]
    CARD_COLUMNS = ["card_id", "customer_id", "card_type"]
    INVOICE_COLUMNS = [
        "transaction_id", "card_id", "amount", "amount_paid",
        "transaction_type", "fraud_flag"
    ]
    USER_COLUMNS = ["username", "password", "role"]

    def __init__(self, create_sample_data=True):
        self._customers = []
        self._cards = []
        self._invoices = []
        self._users = []

        # DataFrames are convenient for the table windows in the view layer.
        self.customer_df = pd.DataFrame(columns=self.CUSTOMER_COLUMNS)
        self.cards_df = pd.DataFrame(columns=self.CARD_COLUMNS)
        self.invoice_df = pd.DataFrame(columns=self.INVOICE_COLUMNS)
        self.users_df = pd.DataFrame(columns=self.USER_COLUMNS)

        if create_sample_data:
            self._create_sample_data()

    def _create_sample_data(self):
        first_names = [
            "Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie",
            "Avery", "Cameron", "Quinn", "Drew", "Robin", "Skyler", "Reese", "Charlie"
        ]
        surnames = [
            "Smith", "Jones", "Brown", "Taylor", "Wilson", "Davies", "Evans",
            "Thomas", "Roberts", "Walker", "Wright", "Thompson", "White", "Hall", "Green"
        ]
        cities = [
            "London", "Manchester", "Birmingham", "Leeds", "Bristol", "Liverpool",
            "Oxford", "York", "Cardiff", "Glasgow", "Edinburgh", "Bath", "Cambridge",
            "Newcastle", "Sheffield"
        ]

        customer_rows = []
        for index in range(15):
            customer_id = f"CUST{index + 1:03d}"
            name = first_names[index]
            surname = surnames[index]
            city = cities[index]
            email = f"customer{index + 1}@example.com"
            phone = f"07{index + 1:09d}"
            password = "CustomerPass123"

            customer = Customer(customer_id, name, surname, city, email, phone, password)
            self._customers.append(customer)
            customer_rows.append({
                "customer_id": customer_id,
                "name": name,
                "surname": surname,
                "city": city,
                "email": email,
                "phone": phone,
                "password": password,
            })

        self.customer_df = pd.DataFrame(customer_rows, columns=self.CUSTOMER_COLUMNS)

        # Seed one debit card per customer, then create ten invoices per customer.
        for index, customer_row in self.customer_df.iterrows():
            customer_id = customer_row["customer_id"]
            card_id = self._generate_card_id()
            card = Card(card_id, customer_id, "Debit")
            self._cards.append(card)
            self.cards_df.loc[len(self.cards_df)] = [card_id, customer_id, "Debit"]

            for invoice_index in range(10):
                amount = float(25 + invoice_index * 5)
                transaction_id = f"INV{index + 1:03d}-{invoice_index + 1:02d}"
                invoice = Invoice(
                    transaction_id, card_id, amount, amount,
                    "Purchase", False
                )
                self._invoices.append(invoice)
                self.invoice_df.loc[len(self.invoice_df)] = [
                    transaction_id, card_id, amount, amount, "Purchase", False
                ]

        # Five staff accounts; customers are represented by Customer records.
        staff = [
            ("admin1", "AdminPass123", "Admin"),
            ("director1", "DirectorPass123", "CityDirector"),
            ("manager1", "ManagerPass123", "Manager"),
            ("manager2", "ManagerPass456", "Manager"),
            ("manager3", "ManagerPass789", "Manager"),
        ]
        for username, password, role in staff:
            self._users.append(User(username, password, role))
            self.users_df.loc[len(self.users_df)] = [username, password, role]

    @staticmethod
    def _generate_card_id():
        return f"{secrets.randbelow(10**16):016d}"

    def create_card(self, customer_id: str, card_type: str):
        """Create a card; return its ID, or 'failed' when the limit is reached."""
        if not isinstance(customer_id, str):
            raise TypeError("customer_id must be a string")
        if not isinstance(card_type, str):
            raise TypeError("card_type must be a string")
        if card_type not in {"Credit", "Debit"}:
            raise ValueError("card_type must be 'Credit' or 'Debit'")
        if customer_id not in self.customer_df["customer_id"].values:
            raise ValueError(f"Unknown customer_id: {customer_id}")

        customer_card_count = int((self.cards_df["customer_id"] == customer_id).sum())
        if customer_card_count >= self.MAX_CARDS_PER_CUSTOMER:
            return "failed"

        card_id = self._generate_card_id()
        existing_ids = set(self.cards_df["card_id"].astype(str))
        while card_id in existing_ids:
            card_id = self._generate_card_id()

        card = Card(card_id, customer_id, card_type)
        self._cards.append(card)
        self.cards_df.loc[len(self.cards_df)] = [card_id, customer_id, card_type]
        return card_id

    # DataFrame accessors for the view's table windows.
    def get_customers_df(self):
        return self.customer_df.copy()

    def get_cards_df(self):
        return self.cards_df.copy()

    def get_invoices_df(self):
        return self.invoice_df.copy()

    def get_users_df(self):
        return self.users_df.copy()

    # Object accessors for code that needs the domain objects.
    def get_customers(self):
        return self._customers.copy()

    def get_cards(self):
        return self._cards.copy()

    def get_invoices(self):
        return self._invoices.copy()

    def get_users(self):
        return self._users.copy()

    def get_customer_by_id(self, customer_id):
        matches = self.customer_df[self.customer_df["customer_id"] == customer_id]
        if matches.empty:
            return None
        index = matches.index[0]
        return self._customers[index]

    def get_invoices_for_customer(self, customer_id):
        card_ids = self.cards_df.loc[
            self.cards_df["customer_id"] == customer_id, "card_id"
        ]
        return self.invoice_df[self.invoice_df["card_id"].isin(card_ids)].copy()
