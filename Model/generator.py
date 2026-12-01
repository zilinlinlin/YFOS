"""Random invoice generator, shared by the Model's sample/fake data and the
Predictor's training data, so both follow exactly the same rules."""

TRANSACTION_TYPES = ["Shopping", "Transfer", "Withdrawal", "Deposit"]

# How much of each invoice a customer pays back (as a fraction of the amount).
# Each card gets one habit, so a customer's past behaviour predicts their future.
PAYMENT_HABITS = {
    "good":    [1, 1, 1.5, 2],
    "average": [0, 0.5, 1, 1, 1.5, 2],
    "poor":    [0, 0, 0.5, 1],
}


def random_habit(rng):
    return rng.choice(list(PAYMENT_HABITS))


def random_invoice_values(rng, habit="average", transaction_type=None):
    """Returns a dict with amount, amount_paid, transaction_type, fraud_flag."""
    amount = round(rng.uniform(5, 500), 2)
    amount_paid = round(amount * rng.choice(PAYMENT_HABITS[habit]), 2)
    transaction_type = transaction_type or rng.choice(TRANSACTION_TYPES)

    # Fraud is more likely for large, unpaid transfers/withdrawals (plus noise),
    # so the fraud model has a real pattern to learn.
    chance = 0.01
    if amount > 350:
        chance += 0.12
    if amount_paid == 0:
        chance += 0.10
    if transaction_type in ("Transfer", "Withdrawal"):
        chance += 0.08

    return {"amount": amount, "amount_paid": amount_paid,
            "transaction_type": transaction_type, "fraud_flag": rng.random() < chance}
