"""The one place the View gets its data from.

Every window is given functions from a client object (get_customers,
update_customer, ...). Right now DemoClient answers them from fake data held
in memory, so the whole View can be run and shown before the Controller
is ready.

When Team C has agreed the messages, write a ControllerClient with the SAME
method names that sends requests through View_API instead, and change one line
in main_window.py. No window needs to change.

DemoClient also does the role checks below, because there is no Controller yet
to do them. Those checks belong in the Controller - this is only a stand-in.

Role rules (from the spec, Part 3):
    Admin         view everything            edit everything
    CityDirector  view own city              edit own city
    Manager       view all customers         edit only assigned customers
    Customer      view own information only  cannot edit
"""

import random

TRANSACTION_TYPES = ["Shopping", "Transfer", "Withdrawal", "Deposit"]

FIRST_NAMES = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie", "Avery",
               "Cameron", "Quinn", "Drew", "Robin", "Skyler", "Reese", "Charlie"]
SURNAMES = ["Smith", "Jones", "Brown", "Taylor", "Wilson", "Davies", "Evans", "Thomas",
            "Roberts", "Walker", "Wright", "Thompson", "White", "Hall", "Green"]
CITIES = ["London", "Manchester", "Birmingham", "Leeds"]

# Demo login details - shown in the login window's demo hint.
DEMO_LOGINS = [
    ("admin1", "AdminPass123", "Admin"),
    ("citydirector1", "DirectorPass123", "CityDirector (London)"),
    ("manager1", "ManagerPass123", "Manager"),
    ("CUST001", "CustomerPass123", "Customer"),
]


class DemoClient:
    def __init__(self):
        self.current_user = None  # dict for whoever is logged in
        self._create_demo_data()

    # ---------- fake data (similar to Model.py's sample data) ----------

    def _create_demo_data(self):
        self.rng = random.Random(42)  # same "random" data every run
        self.customers = []
        self.cards = []
        self.transactions = []

        for i in range(15):
            customer = self._add_customer(FIRST_NAMES[i], SURNAMES[i], CITIES[i % len(CITIES)])
            card_id = self._card_of(customer["customer_id"])
            for _ in range(10):
                self._add_transaction(card_id)

        # Staff users. "city" is for City Directors, "assigned" for Managers.
        # (The Model's User class has neither yet - Team A will need to add them.)
        self.users = [
            {"username": "admin1", "password": "AdminPass123", "role": "Admin"},
            {"username": "citydirector1", "password": "DirectorPass123", "role": "CityDirector",
             "city": "London"},
            {"username": "manager1", "password": "ManagerPass123", "role": "Manager",
             "assigned": ["CUST001", "CUST002", "CUST003"]},
            {"username": "manager2", "password": "ManagerPass456", "role": "Manager",
             "assigned": ["CUST004", "CUST005"]},
            {"username": "manager3", "password": "ManagerPass789", "role": "Manager",
             "assigned": ["CUST006"]},
        ]

    def _add_customer(self, name, surname, city):
        """Creates a customer plus their Debit card (spec: every customer has one card)."""
        number = len(self.customers) + 1
        customer = {
            "customer_id": f"CUST{number:03d}",
            "name": name,
            "surname": surname,
            "city": city,
            "email": f"{name.lower()}.{surname.lower()}{number}@example.com",
            "phone": f"07{number:09d}",
            "password": "CustomerPass123",
        }
        self.customers.append(customer)
        self.cards.append({"card_id": f"4000{number:012d}",
                           "customer_id": customer["customer_id"], "card_type": "Debit"})
        return customer

    def _add_transaction(self, card_id, transaction_type=None, amount=None, amount_paid=None,
                         fraud_flag=None):
        """Adds one invoice. Anything not given is made up at random."""
        if amount is None:
            amount = round(self.rng.uniform(5, 500), 2)
        if amount_paid is None:
            # Unpaid, half paid, fully paid or overpaid (credit), so that some
            # customers end up positive and some negative.
            amount_paid = round(amount * self.rng.choice([0, 0.5, 1, 1, 1.5, 2]), 2)
        transaction = {
            "transaction_id": f"INV{len(self.transactions) + 1:05d}",
            "card_id": card_id,
            "amount": amount,
            "amount_paid": amount_paid,
            "transaction_type": transaction_type or self.rng.choice(TRANSACTION_TYPES),
            "fraud_flag": self.rng.random() < 0.05 if fraud_flag is None else fraud_flag,
        }
        self.transactions.append(transaction)
        return transaction

    def _card_of(self, customer_id):
        for card in self.cards:
            if card["customer_id"] == customer_id:
                return card["card_id"]
        return None

    def _balance_of(self, customer_id):
        """Balance = amount paid - amount owed, over all the customer's transactions."""
        card_id = self._card_of(customer_id)
        return round(sum(t["amount_paid"] - t["amount"]
                         for t in self.transactions if t["card_id"] == card_id), 2)

    def _is_admin(self):
        return self.current_user is not None and self.current_user["role"] == "Admin"

    # ---------- login ----------

    def authenticate(self, username, password):
        """Returns the role if the details are right, otherwise None."""
        for user in self.users:
            if user["username"] == username and user["password"] == password:
                self.current_user = user
                return user["role"]

        # Customers log in with their customer ID
        for customer in self.customers:
            if customer["customer_id"] == username and customer["password"] == password:
                self.current_user = {"username": username, "role": "Customer",
                                     "customer_id": username}
                return "Customer"

        return None

    def logout(self):
        self.current_user = None

    # ---------- permissions (the Controller's job later) ----------

    def _can_view_customer(self, customer):
        role = self.current_user["role"]
        if role in ("Admin", "Manager"):
            return True
        if role == "CityDirector":
            return customer["city"] == self.current_user["city"]
        if role == "Customer":
            return customer["customer_id"] == self.current_user["customer_id"]
        return False

    def can_edit_customer(self, customer):
        role = self.current_user["role"]
        if role == "Admin":
            return True
        if role == "CityDirector":
            return customer["city"] == self.current_user["city"]
        if role == "Manager":
            return customer["customer_id"] in self.current_user["assigned"]
        return False  # Customers are read-only

    # ---------- customers ----------

    def get_customers(self):
        visible = []
        for customer in self.customers:
            if self._can_view_customer(customer):
                row = dict(customer)
                row["balance"] = self._balance_of(customer["customer_id"])
                visible.append(row)
        return visible

    def update_customer(self, customer_id, new_details):
        for customer in self.customers:
            if customer["customer_id"] != customer_id:
                continue
            if not self.can_edit_customer(customer):
                return False, "You do not have permission to edit this customer."
            if "@" not in new_details.get("email", ""):
                return False, "Please enter a valid email address."
            allowed = ("name", "surname", "city", "email", "phone", "password")
            for key in allowed:
                if key in new_details:
                    customer[key] = new_details[key]
            return True, "Customer updated."
        return False, "Customer not found."

    # ---------- transactions ----------

    def get_transactions(self):
        visible_ids = {c["customer_id"] for c in self.customers if self._can_view_customer(c)}
        visible_cards = {card["card_id"] for card in self.cards
                         if card["customer_id"] in visible_ids}
        return [dict(t) for t in self.transactions if t["card_id"] in visible_cards]

    def get_invoices_for_customer(self, customer_id):
        """Return invoices for the customer's cards that the signed-in user can see."""
        if self.current_user is None:
            return []
        card_ids = {card["card_id"] for card in self.cards if card["customer_id"] == customer_id}
        return [invoice for invoice in self.get_transactions() if invoice["card_id"] in card_ids]

    # ---------- statistics ----------

    def get_statistics(self):
        """Statistics over the transactions this user may see.

        Balance = amount paid - amount owed (the spec's suggested formula).
        """
        city_of_card = {}
        for card in self.cards:
            for customer in self.customers:
                if customer["customer_id"] == card["customer_id"]:
                    city_of_card[card["card_id"]] = customer["city"]

        per_city, balance_per_city, by_type = {}, {}, {}
        for t in self.get_transactions():
            city = city_of_card[t["card_id"]]
            per_city[city] = per_city.get(city, 0) + 1
            balance_per_city[city] = balance_per_city.get(city, 0) + t["amount_paid"] - t["amount"]
            by_type[t["transaction_type"]] = by_type.get(t["transaction_type"], 0) + 1

        return {
            "transactions_per_city": per_city,
            "balance_per_city": balance_per_city,
            "transactions_by_type": by_type,
        }

    # ---------- users (Admin only) ----------

    def list_users(self):
        if self.current_user is None or self.current_user["role"] != "Admin":
            return []
        return [{"username": u["username"], "role": u["role"]} for u in self.users]

    # ---------- admin tools (Admin only) ----------

    def apply_monthly_interest(self, rate_percent):
        """Spec Part 6: find every customer with a negative balance and add interest.

        Interest is added as an "Interest" invoice (charged, nothing paid), so the
        balance drops by that much: -100 at 36% -> -136.
        Returns (success, message, changes), where changes is a list of dicts:
        customer_id, name, old_balance, interest, new_balance.
        """
        if not self._is_admin():
            return False, "Only an Admin can apply interest.", []
        if rate_percent <= 0:
            return False, "The interest rate must be more than 0%.", []

        changes = []
        for customer in self.customers:
            old_balance = self._balance_of(customer["customer_id"])
            if old_balance >= 0:
                continue
            interest = round(-old_balance * rate_percent / 100, 2)
            self._add_transaction(self._card_of(customer["customer_id"]),
                                  transaction_type="Interest", amount=interest,
                                  amount_paid=0, fraud_flag=False)
            changes.append({
                "customer_id": customer["customer_id"],
                "name": f"{customer['name']} {customer['surname']}",
                "old_balance": old_balance,
                "interest": interest,
                "new_balance": self._balance_of(customer["customer_id"]),
            })

        if not changes:
            return True, "No customers have a negative balance - nothing to do.", []
        return True, f"Applied {rate_percent:g}% interest to {len(changes)} customers.", changes

    def generate_fake_customers(self, count, transactions_each):
        """Spec Part 8: random customers (name, city, email, phone), each with a card."""
        if not self._is_admin():
            return False, "Only an Admin can generate fake data."
        if count < 1:
            return False, "Choose at least 1 customer."
        for _ in range(count):
            customer = self._add_customer(self.rng.choice(FIRST_NAMES),
                                          self.rng.choice(SURNAMES),
                                          self.rng.choice(CITIES))
            card_id = self._card_of(customer["customer_id"])
            for _ in range(transactions_each):
                self._add_transaction(card_id)
        return True, (f"Added {count} customers with {transactions_each} "
                      f"transactions each.")

    def generate_fake_transactions(self, count):
        """Spec Part 8: random transactions on existing cards."""
        if not self._is_admin():
            return False, "Only an Admin can generate fake data."
        if count < 1:
            return False, "Choose at least 1 transaction."
        for _ in range(count):
            self._add_transaction(self.rng.choice(self.cards)["card_id"])
        return True, f"Added {count} transactions to existing cards."

    # ---------- predictions (AI section) ----------

    def get_predictions(self):
        """The three AI predictions from the spec, over the data this user may see.

        PLACEHOLDER: these use simple rules, not machine learning. The Model team
        should replace them with trained models (e.g. scikit-learn Logistic
        Regression / Random Forest) that return the same dict shape:

          "method":               text describing how the predictions were made
          "customers":            list of dicts - customer_id, name, city, balance,
                                  predicted_balance, will_be_negative (True/False)
          "negative_next_month":  how many customers are predicted negative
          "transactions":         list of dicts - transaction_id, card_id, amount,
                                  transaction_type, fraud_flag,
                                  fraud_probability (0-100)
        """
        customers = []
        for customer in self.get_customers():
            card_id = self._card_of(customer["customer_id"])
            history = [t for t in self.transactions
                       if t["card_id"] == card_id and t["transaction_type"] != "Interest"]
            # Prediction 1: carry on at the average rate of the past ~10 transactions
            # (the spec has about 10 invoices per customer per month)
            average_net = (sum(t["amount_paid"] - t["amount"] for t in history) / len(history)
                           if history else 0)
            predicted = round(customer["balance"] + average_net * 10, 2)
            customers.append({
                "customer_id": customer["customer_id"],
                "name": f"{customer['name']} {customer['surname']}",
                "city": customer["city"],
                "balance": customer["balance"],
                "predicted_balance": predicted,
                "will_be_negative": predicted < 0,
            })

        transactions = []
        for t in self.get_transactions():
            transactions.append({
                "transaction_id": t["transaction_id"],
                "card_id": t["card_id"],
                "amount": t["amount"],
                "transaction_type": t["transaction_type"],
                "fraud_flag": t["fraud_flag"],
                "fraud_probability": self._fraud_probability(t),
            })

        return {
            "method": "Demo rules (placeholder until the Model team adds trained models)",
            "customers": customers,
            # Prediction 2
            "negative_next_month": sum(1 for c in customers if c["will_be_negative"]),
            "transactions": transactions,
        }

    @staticmethod
    def _fraud_probability(t):
        """Prediction 3 (placeholder): rough 0-100% fraud risk for one invoice."""
        if t["fraud_flag"]:
            return 95.0
        if t["transaction_type"] == "Interest":
            return 0.0
        risk = 3.0
        risk += min(t["amount"] / 500, 1) * 30           # bigger amounts are riskier
        if t["amount_paid"] == 0:
            risk += 20                                   # nothing paid back
        if t["transaction_type"] in ("Transfer", "Withdrawal"):
            risk += 15                                   # money leaving the account
        return round(min(risk, 99.0), 1)

    # ---------- chatbot ----------

    def send_chat_message(self, message):
        """Use demo data after login and the original replies in the preview."""
        text = message.casefold()
        if self.current_user is None:
            if "balance" in text or "transaction" in text or "statistics" in text:
                return "Open Statistics to see balances and transaction counts by city."
            if "role" in text or "user" in text:
                return "Open Users to see the username and role for each account."
            fallback = "This bot can help you find statistics or user roles. Try asking about balances."
        else:
            if "balance" in text:
                total = sum(self.get_statistics()["balance_per_city"].values())
                return f"The total balance across the customers you can see is £{total:,.2f}."
            if "fraud" in text:
                count = sum(1 for t in self.get_transactions() if t["fraud_flag"])
                return f"There are {count} transactions flagged as fraud that you can see."
            if "customer" in text:
                return f"You can see {len(self.get_customers())} customers."
            fallback = "I'm a chatbot. Try asking about balance, fraud or customers."
        if "hi" in text:
            return "Ask meaningful questions PLEASE, what's your issue bro"
        if "how are you" in text:
            return "I'm good, thank you! How are you?"
        if "bruh" in text or "huh" in text:
            return "BE POLITE!! (Bot got ragebaited, QUITTING...)"
        return fallback


# Logins for the real Model's sample data (shown on the login page).
MODEL_LOGINS = [
    ("admin1", "AdminPass123", "Admin"),
    ("director1", "DirectorPass123", "CityDirector (London)"),
    ("manager1", "ManagerPass123", "Manager"),
    ("CUST001", "CustomerPass123", "Customer"),
]


class ControllerClient:
    """Same methods as DemoClient, but every call goes through View_API to the
    Controller and on to the Model. The chatbot still uses DemoClient's replies.
    """

    LOGINS = MODEL_LOGINS

    def __init__(self, view_api):
        self.api = view_api
        self._chat = DemoClient()

    def _call(self, action, **args):
        reply = self.api.send_request(action, **args)
        if not reply.get("ok"):
            raise RuntimeError(reply.get("error", "Request failed"))
        return reply["result"]

    def authenticate(self, username, password):
        return self._call("authenticate", username=username, password=password)

    def logout(self):
        self._call("logout")

    def get_customers(self):
        return self._call("get_customers")

    def can_edit_customer(self, customer):
        # The Model adds "can_edit" to each customer it sends (and re-checks on save)
        return bool(customer.get("can_edit"))

    def update_customer(self, customer_id, new_details):
        success, message = self._call("update_customer", customer_id=customer_id,
                                      details=new_details)
        return success, message

    def get_transactions(self):
        return self._call("get_transactions")

    def get_invoices_for_customer(self, customer_id):
        return self._call("get_invoices_for_customer", customer_id=customer_id)

    def get_statistics(self):
        return self._call("get_statistics")

    def list_users(self):
        return self._call("list_users")

    def get_predictions(self):
        return self._call("get_predictions")

    def apply_monthly_interest(self, rate_percent):
        success, message, changes = self._call("apply_monthly_interest",
                                               rate_percent=rate_percent)
        return success, message, changes

    def generate_fake_customers(self, count, transactions_each):
        success, message = self._call("generate_fake_customers", count=count,
                                      transactions_each=transactions_each)
        return success, message

    def generate_fake_transactions(self, count):
        success, message = self._call("generate_fake_transactions", count=count)
        return success, message

    def send_chat_message(self, message):
        return self._chat.send_chat_message(message)
