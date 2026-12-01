class Model:
    def __init__(self):
        self.__customers = []
        self.__cards = []
        self.__invoices = []
        self.__users = []

        self.__create_sample_data()

    def __create_sample_data(self):
        first_names = [
            "Alex", "Jordan", "Taylor", "Morgan", "Casey",
            "Riley", "Jamie", "Avery", "Cameron", "Quinn",
            "Drew", "Robin", "Skyler", "Reese", "Charlie"
        ]

        surnames = [
            "Smith", "Jones", "Brown", "Taylor", "Wilson",
            "Davies", "Evans", "Thomas", "Roberts", "Walker",
            "Wright", "Thompson", "White", "Hall", "Green"
        ]

        cities = [
            "London", "Manchester", "Birmingham", "Leeds", "Bristol",
            "Liverpool", "Oxford", "York", "Cardiff", "Glasgow",
            "Edinburgh", "Bath", "Cambridge", "Newcastle", "Sheffield"
        ]

        # Create 15 customers, one card per customer, and 10 invoices per customer.
        for i in range(15):
            customer_id = f"CUST{i + 1:03d}"

            customer = Customer(
                customer_id,
                first_names[i],
                surnames[i],
                cities[i],
                f"customer{i + 1}@example.com",
                f"07{i + 1:09d}",
                "CustomerPass123"
            )
            self.__customers.append(customer)

            card_id = f"{i + 1:016d}"
            card = Card(card_id, customer_id, "Debit")
            self.__cards.append(card)

            for j in range(10):
                invoice = Invoice(
                    transaction_id=f"INV{i + 1:03d}-{j + 1:02d}",
                    card_id=card_id,
                    amount=25.00 + (j * 5),
                    amount_paid=25.00 + (j * 5),
                    transaction_type="Purchase",
                    fraud_flag=False
                )
                self.__invoices.append(invoice)

        # Five staff users (customers have their own customer records).
        self.__users = [
            User("admin1", "AdminPass123", "Admin"),
            User("citydirector1", "DirectorPass123", "CityDirector"),
            User("manager1", "ManagerPass123", "Manager"),
            User("manager2", "ManagerPass456", "Manager"),
            User("manager3", "ManagerPass789", "Manager")
        ]

    # Accessors for the view layer
    def get_customers(self):
        return self.__customers.copy()

    def get_cards(self):
        return self.__cards.copy()

    def get_invoices(self):
        return self.__invoices.copy()

    def get_users(self):
        return self.__users.copy()

    # Optional lookup helpers
    def get_customer_by_id(self, customer_id):
        for customer in self.__customers:
            if customer.customer_id == customer_id:
                return customer
        return None

    def get_invoices_for_card(self, card_id):
        return [
            invoice for invoice in self.__invoices
            if invoice.card_id == card_id
        ]