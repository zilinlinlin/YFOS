"""Read-only replies shared by the connected chatbot and the demo."""

import re


CUSTOMER_ID = re.compile(r"\bcust\d+\b")
INVOICE_ID = re.compile(r"\binv\d+(?:-\d+)?\b")
INVOICE_WORDS = {
    "invoice", "invoices", "transaction", "transactions", "history", "unpaid",
    "outstanding", "owe", "fraud", "flagged",
}
CUSTOMER_FIELDS = INVOICE_WORDS | {
    "balance", "balances", "profile", "details", "name", "email", "phone", "city",
}


def chatbot_reply(message, *, role, username, get_customers, get_transactions,
                  get_invoices_for_customer, get_statistics, list_users, demo_dashboard=False):
    """Answer questions using the data accessors for the active session."""
    text = message.strip().casefold()
    question = text.rstrip("?!.,")
    words = set(re.findall(r"\w+", text))

    if question in {"help", "what can you do", "what can i ask"}:
        return _help_reply(role)

    if role is not None:
        if question in {"my role", "what is my role", "who am i",
                        "my username", "what is my username"}:
            return f"You are signed in as {username} ({role})."

        if words & {"password", "passwords", "pin", "pins", "cvv"}:
            return "The chatbot cannot display passwords, PINs or card security codes."

        customer_match = CUSTOMER_ID.search(text)
        invoice_match = INVOICE_ID.search(text)
        personal_question = not words.isdisjoint(CUSTOMER_FIELDS) or {"customer", "id"} <= words
        if customer_match or (role == "Customer" and personal_question):
            customer_id = customer_match[0].upper() if customer_match else username
            customer = next((c for c in get_customers() if c["customer_id"] == customer_id), None)
            if customer is None:
                return "That customer is unavailable for your account."
            return _customer_reply(customer, words, invoice_match, get_invoices_for_customer)

        if invoice_match:
            return _invoice_reply(get_transactions(), words, invoice_match)

        if "staff" in words and words & {"list", "show", "users", "accounts"}:
            if role != "Admin":
                return "Only admins can view staff accounts."
            staff = [f"{user['username']} ({user['role']})" for user in list_users()]
            return "Staff accounts:\n" + "\n".join(staff) if staff else "No staff accounts found."

        if role != "Customer":
            statistics_question = words & {
                "statistics", "stats", "transaction", "transactions", "balance", "summary",
            }
            if statistics_question and ("by city" in text or "by type" in text):
                return _statistics_reply(text, get_statistics())
            if "total balance" in text or "combined balance" in text:
                return _balance_summary(get_statistics())
            if "how many customers" in text or words == {"customer", "count"}:
                return f"You can see {len(get_customers())} customers."
            if "fraud" in words and words & {"count", "many", "flag", "flagged"}:
                return _fraud_summary(get_transactions())

    if demo_dashboard and role is not None:
        if "balance" in text:
            return _balance_summary(get_statistics())
        if "fraud" in text:
            return _fraud_summary(get_transactions())
        if "customer" in text:
            return f"You can see {len(get_customers())} customers."
        fallback = "I'm a chatbot. Try asking about balance, fraud or customers."
    else:
        if "balance" in text or "transaction" in text or "statistics" in text:
            return "Open Statistics to see balances and transaction counts by city."
        if "role" in text or "user" in text:
            return "Open Users to see the username and role for each account."
        fallback = "This bot can help you find statistics or user roles. Try asking about balances."

    if "hi" in text:
        return "Ask meaningful questions PLEASE, what's your issue bro"
    if "how are you" in text:
        return "I'm good, thank you! How are you?"
    if "bruh" in text or "huh" in text:
        return "BE POLITE!! (Bot got ragebaited, QUITTING...)"
    return fallback


def _help_reply(role):
    if role is None:
        return "Try 'statistics', 'users' or 'how are you'. Sign in to ask about account data."
    if role == "Customer":
        return (
            "Try 'my balance', 'my details', 'my email', 'my recent transactions', "
            "'my unpaid invoices' or 'invoice INV00001'."
        )
    examples = (
        "Try 'balance for CUST001', 'details for CUST001', 'invoices for CUST001', "
        "'total balance', 'how many customers can I see?', 'fraud count' or 'statistics by city'."
    )
    if role == "Admin":
        examples += " You can also ask 'list staff users'."
    return examples


def _customer_reply(customer, words, invoice_match, get_invoices_for_customer):
    customer_id = customer["customer_id"]
    if invoice_match or words & INVOICE_WORDS:
        return _invoice_reply(get_invoices_for_customer(customer_id), words, invoice_match)

    if words & {"balance", "balances"}:
        return f"Balance for {customer_id}: {_money(customer['balance'])}."

    name = f"{customer['name']} {customer['surname']}"
    details = {
        "name": ("Name", name),
        "city": ("City", customer["city"]),
        "email": ("Email", customer["email"]),
        "phone": ("Phone", customer["phone"]),
        "id": ("Customer ID", customer_id),
    }
    requested = [f"{label}: {value}" for field, (label, value) in details.items() if field in words]
    if requested and not words & {"profile", "details"}:
        return "\n".join(requested)
    return "\n".join(f"{label}: {value}" for label, value in details.values())


def _invoice_reply(invoices, words, invoice_match):
    if invoice_match:
        invoice_id = invoice_match[0].upper()
        invoice = next((row for row in invoices if row["transaction_id"] == invoice_id), None)
        if invoice is None:
            return "That invoice is unavailable for your account."
        return _format_invoice(invoice)

    if words & {"unpaid", "outstanding", "owe"}:
        outstanding = [row["amount"] - row["amount_paid"] for row in invoices
                       if row["amount"] > row["amount_paid"]]
        return f"Outstanding invoice payments: {_money(sum(outstanding))} across {len(outstanding)} invoices."
    if words & {"fraud", "flagged"}:
        return _fraud_summary(invoices)
    if "count" in words or {"how", "many"} <= words:
        return f"There are {len(invoices)} invoices."
    if not invoices:
        return "There are no invoices for this customer."

    recent = [_format_invoice(invoice) for invoice in reversed(invoices[-5:])]
    return f"Latest {len(recent)} of {len(invoices)} recorded invoices:\n" + "\n".join(recent)


def _format_invoice(invoice):
    amount = _money(invoice["amount"])
    paid = _money(invoice["amount_paid"])
    flagged = " · flagged for fraud" if invoice["fraud_flag"] else ""
    return (
        f"{invoice['transaction_id']} · {invoice['transaction_type']} · "
        f"{amount} charged · {paid} paid{flagged}"
    )


def _statistics_reply(text, statistics):
    if "by type" in text:
        rows = [f"{kind}: {count}" for kind, count in sorted(statistics["transactions_by_type"].items())]
        return "Transactions by type:\n" + "\n".join(rows) if rows else "No transactions to report."

    counts = statistics["transactions_per_city"]
    balances = statistics["balance_per_city"]
    rows = [
        f"{city}: {counts.get(city, 0)} transactions, {_money(balances.get(city, 0))} balance"
        for city in sorted(counts.keys() | balances.keys())
    ]
    return "Statistics by city:\n" + "\n".join(rows) if rows else "No city statistics to report."


def _balance_summary(statistics):
    total = sum(statistics["balance_per_city"].values())
    return f"The total balance across the customers you can see is £{total:,.2f}."


def _fraud_summary(invoices):
    count = sum(1 for invoice in invoices if invoice["fraud_flag"])
    return f"There are {count} transactions flagged as fraud that you can see."


def _money(value):
    sign = "-" if value < 0 else ""
    return f"{sign}£{abs(value):,.2f}"
