import random
import secrets

import pandas as pd

from .Card import Card
from .Customer import Customer
from .Invoice import Invoice
from .User import User
from .generator import TRANSACTION_TYPES, random_habit, random_invoice_values
from .Predictor import Predictor
from .chatbot import chatbot_reply


class Model:
    """Owns application data and the business logic, and answers View requests.

    Requests arrive through Model_API as {"action": ..., "args": {...}} and are
    answered by handle_request(). Results are plain lists/dicts so they can be
    sent as JSON.

    NOTE: the role checks (who may see/edit what) live here for now because the
    Controller only relays bytes. The spec puts them in the Controller, so they
    can move there once the Controller reads the requests.
    """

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

    TRANSACTION_TYPES = TRANSACTION_TYPES
    FIRST_NAMES = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie",
                   "Avery", "Cameron", "Quinn", "Drew", "Robin", "Skyler", "Reese", "Charlie"]
    SURNAMES = ["Smith", "Jones", "Brown", "Taylor", "Wilson", "Davies", "Evans",
                "Thomas", "Roberts", "Walker", "Wright", "Thompson", "White", "Hall", "Green"]
    CITIES = ["London", "Manchester", "Birmingham", "Leeds"]

    def __init__(self, create_sample_data=True):
        self._customers = []
        self._cards = []
        self._invoices = []
        self._users = []
        self.current_user = None  # the User (or customer login) making requests
        self.rng = random.Random(42)
        self._habits = {}  # card_id -> payment habit (see generator.py)
        self._predictor = Predictor()

        if create_sample_data:
            self._create_sample_data()

    # ================= sample data =================

    def _create_sample_data(self):
        # 15 customers, one debit card each, 10 invoices per customer
        for index in range(15):
            customer = self._add_customer(self.FIRST_NAMES[index], self.SURNAMES[index],
                                          self.CITIES[index % len(self.CITIES)])
            card_id = self._card_ids_of(customer.customer_id)[0]
            for _ in range(10):
                self._add_invoice(card_id)

        # Five staff accounts; customers log in with their customer ID.
        self._users = [
            User("admin1", "AdminPass123", "Admin"),
            User("director1", "DirectorPass123", "CityDirector", city="London"),
            User("manager1", "ManagerPass123", "Manager",
                 assigned_customers=["CUST001", "CUST002", "CUST003"]),
            User("manager2", "ManagerPass456", "Manager",
                 assigned_customers=["CUST004", "CUST005"]),
            User("manager3", "ManagerPass789", "Manager", assigned_customers=["CUST006"]),
        ]

    def _add_customer(self, name, surname, city):
        number = len(self._customers) + 1
        customer = Customer(f"CUST{number:03d}", name, surname, city,
                            f"customer{number}@example.com", f"07{number:09d}",
                            "CustomerPass123")
        self._customers.append(customer)
        self.create_card(customer.customer_id, "Debit")
        return customer

    def _add_invoice(self, card_id, transaction_type=None, amount=None, amount_paid=None,
                     fraud_flag=None):
        """Adds one invoice; anything not given is random."""
        values = random_invoice_values(self.rng, self._habits.get(card_id, "average"),
                                       transaction_type)
        if amount is not None:
            values["amount"] = amount
        if amount_paid is not None:
            values["amount_paid"] = amount_paid
        if fraud_flag is not None:
            values["fraud_flag"] = fraud_flag
        invoice = Invoice(f"INV{len(self._invoices) + 1:05d}", card_id, values["amount"],
                          values["amount_paid"], values["transaction_type"],
                          values["fraud_flag"])
        self._invoices.append(invoice)
        return invoice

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
        if self._find_customer(customer_id) is None:
            raise ValueError(f"Unknown customer_id: {customer_id}")
        if len(self._card_ids_of(customer_id)) >= self.MAX_CARDS_PER_CUSTOMER:
            return "failed"

        existing_ids = {card.card_id for card in self._cards}
        card_id = self._generate_card_id()
        while card_id in existing_ids:
            card_id = self._generate_card_id()

        self._cards.append(Card(card_id, customer_id, card_type))
        self._habits[card_id] = random_habit(self.rng)  # how this card's owner pays
        return card_id

    # ================= plain-dict helpers =================

    @staticmethod
    def _customer_dict(c):
        return {"customer_id": c.customer_id, "name": c.name, "surname": c.surname,
                "city": c.city, "email": c.email, "phone": c.phone, "password": c.password}

    @staticmethod
    def _invoice_dict(i):
        return {"transaction_id": i.transaction_id, "card_id": i.card_id,
                "amount": float(i.amount), "amount_paid": float(i.amount_paid),
                "transaction_type": i.transaction_type, "fraud_flag": bool(i.fraud_flag)}

    def _find_customer(self, customer_id):
        for customer in self._customers:
            if customer.customer_id == customer_id:
                return customer
        return None

    def _card_ids_of(self, customer_id):
        return [card.card_id for card in self._cards if card.customer_id == customer_id]

    def _customer_of_card(self, card_id):
        for card in self._cards:
            if card.card_id == card_id:
                return self._find_customer(card.customer_id)
        return None

    def _invoices_of(self, customer_id):
        card_ids = set(self._card_ids_of(customer_id))
        return [i for i in self._invoices if i.card_id in card_ids]

    def balance_of(self, customer_id):
        """Balance = amount paid - amount owed, over all the customer's invoices."""
        return round(sum(i.amount_paid - i.amount for i in self._invoices_of(customer_id)), 2)

    # ================= DataFrame / object accessors (kept from before) =================

    @property
    def customer_df(self):
        return pd.DataFrame([self._customer_dict(c) for c in self._customers],
                            columns=self.CUSTOMER_COLUMNS)

    @property
    def cards_df(self):
        return pd.DataFrame([[c.card_id, c.customer_id, c.card_type] for c in self._cards],
                            columns=self.CARD_COLUMNS)

    @property
    def invoice_df(self):
        return pd.DataFrame([self._invoice_dict(i) for i in self._invoices],
                            columns=self.INVOICE_COLUMNS)

    @property
    def users_df(self):
        return pd.DataFrame([[u.username, u.password, u.role] for u in self._users],
                            columns=self.USER_COLUMNS)

    def get_customers_df(self):
        return self.customer_df

    def get_cards_df(self):
        return self.cards_df

    def get_invoices_df(self):
        return self.invoice_df

    def get_users_df(self):
        return self.users_df

    def get_customers(self):
        return self._customers.copy()

    def get_cards(self):
        return self._cards.copy()

    def get_invoices(self):
        return self._invoices.copy()

    def get_users(self):
        return self._users.copy()

    def get_customer_by_id(self, customer_id):
        return self._find_customer(customer_id)

    def get_invoices_for_customer(self, customer_id):
        card_ids = self._card_ids_of(customer_id)
        df = self.invoice_df
        return df[df["card_id"].isin(card_ids)].copy()

    # ================= login and permissions =================

    def authenticate(self, username, password):
        """Returns the role, or None if the details are wrong."""
        for user in self._users:
            if user.username == username and user.password == password:
                self.current_user = user
                return user.role
        customer = self._find_customer(username)
        if customer is not None and customer.password == password:
            self.current_user = User(username, password, "Customer")
            return "Customer"
        self.current_user = None
        return None

    def logout(self):
        self.current_user = None
        return True

    def _role(self):
        return self.current_user.role if self.current_user else None

    def _can_view(self, customer):
        role = self._role()
        if role in ("Admin", "Manager"):
            return True
        if role == "CityDirector":
            return customer.city == self.current_user.city
        if role == "Customer":
            return customer.customer_id == self.current_user.username
        return False

    def _can_edit(self, customer):
        role = self._role()
        if role == "Admin":
            return True
        if role == "CityDirector":
            return customer.city == self.current_user.city
        if role == "Manager":
            return customer.customer_id in self.current_user.assigned_customers
        return False

    def _visible_customers(self):
        return [c for c in self._customers if self._can_view(c)]

    def _visible_invoices(self):
        card_ids = {card_id for c in self._visible_customers()
                    for card_id in self._card_ids_of(c.customer_id)}
        return [i for i in self._invoices if i.card_id in card_ids]

    # ================= requests from the View =================

    def customer_records(self):
        records = []
        for customer in self._visible_customers():
            row = self._customer_dict(customer)
            row["balance"] = self.balance_of(customer.customer_id)
            row["can_edit"] = self._can_edit(customer)
            records.append(row)
        return records

    def transaction_records(self):
        return [self._invoice_dict(i) for i in self._visible_invoices()]

    def customer_transaction_records(self, customer_id):
        customer = self._find_customer(customer_id)
        if customer is None or not self._can_view(customer):
            return []
        return [self._invoice_dict(i) for i in self._invoices_of(customer_id)]

    def user_records(self):
        if self._role() != "Admin":
            return []
        return [{"username": u.username, "role": u.role} for u in self._users]

    def update_customer(self, customer_id, details):
        customer = self._find_customer(customer_id)
        if customer is None:
            return [False, "Customer not found."]
        if not self._can_edit(customer):
            return [False, "You do not have permission to edit this customer."]
        if "@" not in details.get("email", customer.email):
            return [False, "Please enter a valid email address."]
        for key in ("name", "surname", "city", "email", "phone", "password"):
            if key in details:
                setattr(customer, key, details[key])  # customer_id is never changed
        return [True, "Customer updated."]

    def statistics(self):
        per_city, balance_per_city, by_type = {}, {}, {}
        for invoice in self._visible_invoices():
            city = self._customer_of_card(invoice.card_id).city
            per_city[city] = per_city.get(city, 0) + 1
            balance_per_city[city] = round(
                balance_per_city.get(city, 0) + invoice.amount_paid - invoice.amount, 2)
            by_type[invoice.transaction_type] = by_type.get(invoice.transaction_type, 0) + 1
        return {"transactions_per_city": per_city, "balance_per_city": balance_per_city,
                "transactions_by_type": by_type}

    def apply_monthly_interest(self, rate_percent):
        """Adds an "Interest" invoice to every customer with a negative balance."""
        if self._role() != "Admin":
            return [False, "Only an Admin can apply interest.", []]
        if rate_percent <= 0:
            return [False, "The interest rate must be more than 0%.", []]
        changes = []
        for customer in self._customers:
            old_balance = self.balance_of(customer.customer_id)
            if old_balance >= 0:
                continue
            interest = round(-old_balance * rate_percent / 100, 2)
            self._add_invoice(self._card_ids_of(customer.customer_id)[0], "Interest",
                              interest, 0, False)
            changes.append({"customer_id": customer.customer_id,
                            "name": f"{customer.name} {customer.surname}",
                            "old_balance": old_balance, "interest": interest,
                            "new_balance": self.balance_of(customer.customer_id)})
        if not changes:
            return [True, "No customers have a negative balance - nothing to do.", []]
        return [True, f"Applied {rate_percent:g}% interest to {len(changes)} customers.", changes]

    def generate_fake_customers(self, count, transactions_each):
        if self._role() != "Admin":
            return [False, "Only an Admin can generate fake data."]
        if count < 1:
            return [False, "Choose at least 1 customer."]
        for _ in range(count):
            customer = self._add_customer(self.rng.choice(self.FIRST_NAMES),
                                          self.rng.choice(self.SURNAMES),
                                          self.rng.choice(self.CITIES))
            for _ in range(transactions_each):
                self._add_invoice(self._card_ids_of(customer.customer_id)[0])
        return [True, f"Added {count} customers with {transactions_each} transactions each."]

    def generate_fake_transactions(self, count):
        if self._role() != "Admin":
            return [False, "Only an Admin can generate fake data."]
        if count < 1:
            return [False, "Choose at least 1 transaction."]
        for _ in range(count):
            self._add_invoice(self.rng.choice(self._cards).card_id)
        return [True, f"Added {count} transactions to existing cards."]

    def predictions(self):
        """The spec's 3 AI predictions, made by the trained models in Predictor.py."""
        if not self._predictor.trained:
            self._predictor.train()
        visible = self._visible_customers()
        rows = []
        for customer in visible:
            history = [self._invoice_dict(i) for i in self._invoices_of(customer.customer_id)
                       if i.transaction_type != "Interest"]
            rows.append((self.balance_of(customer.customer_id), history))
        results = self._predictor.predict_customers(rows)

        customers = []
        for customer, (balance, _), (will_be_negative, predicted) in zip(visible, rows, results):
            customers.append({"customer_id": customer.customer_id,
                              "name": f"{customer.name} {customer.surname}",
                              "city": customer.city, "balance": balance,
                              "predicted_balance": predicted,
                              "will_be_negative": will_be_negative})

        transactions = [self._invoice_dict(i) for i in self._visible_invoices()]
        to_score = [t for t in transactions if t["transaction_type"] != "Interest"]
        scores = iter(self._predictor.fraud_probabilities(to_score))
        for t in transactions:
            # Interest is charged by the bank itself, so it can't be fraud
            t["fraud_probability"] = (0.0 if t["transaction_type"] == "Interest"
                                      else next(scores))
            del t["amount_paid"]

        return {"method": self._predictor.summary,
                "customers": customers,
                "negative_next_month": sum(c["will_be_negative"] for c in customers),
                "transactions": transactions}

    def send_chat_message(self, message):
        return chatbot_reply(
            message,
            role=self._role(),
            username=self.current_user.username if self.current_user else None,
            get_customers=self.customer_records,
            get_transactions=self.transaction_records,
            get_invoices_for_customer=self.customer_transaction_records,
            get_statistics=self.statistics,
            list_users=self.user_records,
        )

    # ================= request dispatcher (used by Model_API) =================

    def handle_request(self, request):
        """{"action": name, "args": {...}} -> {"ok": True, "result": ...} or an error."""
        actions = {
            "authenticate": self.authenticate,
            "logout": self.logout,
            "get_customers": self.customer_records,
            "update_customer": self.update_customer,
            "get_transactions": self.transaction_records,
            "get_invoices_for_customer": self.customer_transaction_records,
            "list_users": self.user_records,
            "get_statistics": self.statistics,
            "get_predictions": self.predictions,
            "send_chat_message": self.send_chat_message,
            "apply_monthly_interest": self.apply_monthly_interest,
            "generate_fake_customers": self.generate_fake_customers,
            "generate_fake_transactions": self.generate_fake_transactions,
        }
        action = request.get("action")
        if action not in actions:
            return {"ok": False, "error": f"Unknown action: {action}"}
        try:
            return {"ok": True, "result": actions[action](**request.get("args", {}))}
        except Exception as error:
            return {"ok": False, "error": f"{type(error).__name__}: {error}"}
