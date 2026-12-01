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
        rng = random.Random(42)  # same "random" data every run
        first_names = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Jamie",
                       "Avery", "Cameron", "Quinn", "Drew", "Robin", "Skyler", "Reese", "Charlie"]
        surnames = ["Smith", "Jones", "Brown", "Taylor", "Wilson", "Davies", "Evans",
                    "Thomas", "Roberts", "Walker", "Wright", "Thompson", "White", "Hall", "Green"]
        cities = ["London", "Manchester", "Birmingham", "Leeds"]

        self.customers = []
        self.cards = []
        self.transactions = []

        for i in range(15):
            customer_id = f"CUST{i + 1:03d}"
            self.customers.append({
                "customer_id": customer_id,
                "name": first_names[i],
                "surname": surnames[i],
                "city": cities[i % len(cities)],
                "email": f"customer{i + 1}@example.com",
                "phone": f"07{i + 1:09d}",
                "password": "CustomerPass123",
            })

            card_id = f"4000{i + 1:012d}"
            self.cards.append({"card_id": card_id, "customer_id": customer_id, "card_type": "Debit"})

            for j in range(10):
                amount = round(rng.uniform(5, 500), 2)
                self.transactions.append({
                    "transaction_id": f"INV{i + 1:03d}-{j + 1:02d}",
                    "card_id": card_id,
                    "amount": amount,
                    "amount_paid": round(amount * rng.choice([0, 0.5, 1, 1]), 2),
                    "transaction_type": rng.choice(TRANSACTION_TYPES),
                    "fraud_flag": rng.random() < 0.05,
                })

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
        return [dict(c) for c in self.customers if self._can_view_customer(c)]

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

    # ---------- chatbot ----------

    def send_chat_message(self, message):
        """Very simple canned replies until a real chatbot exists."""
        text = message.lower()
        if "balance" in text:
            total = sum(self.get_statistics()["balance_per_city"].values())
            return f"The total balance across the customers you can see is £{total:,.2f}."
        if "fraud" in text:
            count = sum(1 for t in self.get_transactions() if t["fraud_flag"])
            return f"There are {count} transactions flagged as fraud that you can see."
        if "customer" in text:
            return f"You can see {len(self.get_customers())} customers."
        if text.strip().rstrip(" .,!?") in ("hi", "how are you"):
            return "THE BOT GOT RAGEBAITED, PLS QUIT"
        return "I'm a demo chatbot. Try asking about balance, fraud or customers."
