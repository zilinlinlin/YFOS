"""Machine-learning predictions for the spec's "Advanced AI Section".

  Prediction 1  Will this customer have a negative balance next month?   (Yes/No)
                -> Logistic Regression classifier
  Prediction 2  How many customers will have a negative balance next month?
                -> count of Prediction 1's "Yes" answers; next month's balance
                   itself is estimated with a Random Forest Regressor
  Prediction 3  Probability that an invoice is fraudulent (0-100%)
                -> Logistic Regression classifier

Training data: the sample data only holds one month (10 invoices) per customer,
so there is no "next month" to learn from. The models are therefore trained on
simulated customer histories made by the SAME generator as the sample data
(generator.py), 20 invoices = 2 months each, then tested on a held-out 25%.
"""

import random

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, mean_absolute_error, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .generator import TRANSACTION_TYPES, random_habit, random_invoice_values

MONTH = 10  # invoices per customer per month (as in the spec's sample data)


def customer_features(balance, history):
    """Features describing a customer's recent behaviour.

    history: their invoices (dicts) oldest first, without Interest charges.
    """
    recent = history[-MONTH:]
    if not recent:
        return [balance, 0.0, 0.0, 1.0, 0.0]
    owed = sum(i["amount"] for i in recent)
    paid = sum(i["amount_paid"] for i in recent)
    return [
        balance,                                                  # where they are now
        (paid - owed) / len(recent),                              # average net per invoice
        sum(i["amount_paid"] == 0 for i in recent) / len(recent),  # share left unpaid
        paid / owed if owed else 1.0,                             # share of money paid back
        owed / len(recent),                                       # average invoice size
    ]


def invoice_features(invoice):
    amount = invoice["amount"]
    paid = invoice["amount_paid"]
    return [amount, paid / amount if amount else 1.0, float(paid == 0)] + [
        float(invoice["transaction_type"] == t) for t in TRANSACTION_TYPES]


class Predictor:
    def __init__(self, simulated_customers=500, seed=7):
        self.simulated_customers = simulated_customers
        self.seed = seed
        self.trained = False

    # ---------- training ----------

    def _simulate(self):
        """Simulated customers with 2 months of history each."""
        rng = random.Random(self.seed)
        customer_rows, negative_labels, balance_targets, invoices = [], [], [], []
        for _ in range(self.simulated_customers):
            habit = random_habit(rng)
            history = [random_invoice_values(rng, habit) for _ in range(2 * MONTH)]
            invoices.extend(history)
            this_month = history[:MONTH]
            balance_now = sum(i["amount_paid"] - i["amount"] for i in this_month)
            balance_next = sum(i["amount_paid"] - i["amount"] for i in history)
            customer_rows.append(customer_features(balance_now, this_month))
            negative_labels.append(balance_next < 0)
            balance_targets.append(balance_next)
        return (np.array(customer_rows), np.array(negative_labels),
                np.array(balance_targets), invoices)

    def train(self):
        X, negative, balance_next, invoices = self._simulate()
        (X_train, X_test, neg_train, neg_test,
         bal_train, bal_test) = train_test_split(X, negative, balance_next, test_size=0.25,
                                                 random_state=0)

        # Prediction 1: Logistic Regression -> Yes/No
        self.negative_model = make_pipeline(StandardScaler(), LogisticRegression())
        self.negative_model.fit(X_train, neg_train)
        accuracy = accuracy_score(neg_test, self.negative_model.predict(X_test))

        # Prediction 2 (supporting): Random Forest Regressor -> next month's balance
        self.balance_model = RandomForestRegressor(n_estimators=100, random_state=0)
        self.balance_model.fit(X_train, bal_train)
        balance_error = mean_absolute_error(bal_test, self.balance_model.predict(X_test))

        # Prediction 3: Logistic Regression -> fraud probability
        F = np.array([invoice_features(i) for i in invoices])
        fraud = np.array([i["fraud_flag"] for i in invoices])
        F_train, F_test, fraud_train, fraud_test = train_test_split(
            F, fraud, test_size=0.25, random_state=0, stratify=fraud)
        self.fraud_model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
        self.fraud_model.fit(F_train, fraud_train)
        auc = roc_auc_score(fraud_test, self.fraud_model.predict_proba(F_test)[:, 1])

        self.summary = (
            f"Negative balance: Logistic Regression ({accuracy:.0%} accurate on test data). "
            f"Next balance: Random Forest Regressor (average error £{balance_error:,.0f}). "
            f"Fraud: Logistic Regression (ROC AUC {auc:.2f}). "
            f"Trained on {self.simulated_customers} simulated customers.")
        self.trained = True

    # ---------- predicting ----------

    def predict_customers(self, rows):
        """rows: list of (balance, history). Returns [(will_be_negative, predicted_balance)]."""
        if not self.trained:
            self.train()
        if not rows:
            return []
        X = np.array([customer_features(balance, history) for balance, history in rows])
        negative = self.negative_model.predict(X)
        balances = self.balance_model.predict(X)
        return [(bool(n), round(float(b), 2)) for n, b in zip(negative, balances)]

    def fraud_probabilities(self, invoices):
        """invoices: list of invoice dicts. Returns a 0-100 probability for each."""
        if not self.trained:
            self.train()
        if not invoices:
            return []
        F = np.array([invoice_features(i) for i in invoices])
        return [round(float(p) * 100, 1) for p in self.fraud_model.predict_proba(F)[:, 1]]
