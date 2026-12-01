class Invoice():
    def __init__(self,transaction_id,card_id,amount,amount_paid,transaction_type,fraud_flag):
        self.__transaction_id = transaction_id
        self.__card_id = card_id
        self.__amount = amount
        self.__amount_paid = amount_paid
        self.__fraud_flag = fraud_flag
        self.__transaction_type = transaction_type

    ## Methods
    @property
    def transaction_id(self):
        return self.__transaction_id

    @property
    def card_id(self):
        return self.__card_id

    @card_id.setter
    def card_id(self, card_id):
        self.__card_id = card_id

    @property
    def amount(self):
        return self.__amount

    @amount.setter
    def amount(self, amount):
        self.__amount = amount

    @property
    def amount_paid(self):
        return self.__amount_paid

    @amount_paid.setter
    def amount_paid(self, amount_paid):
        self.__amount_paid = amount_paid

    @property
    def transaction_type(self):
        return self.__transaction_type

    @transaction_type.setter
    def transaction_type(self, transaction_type):
        self.__transaction_type = transaction_type

    @property
    def fraud_flag(self):
        return self.__fraud_flag

    @fraud_flag.setter
    def fraud_flag(self, fraud_flag):
        self.__fraud_flag = fraud_flag

    def print_invoice(self):
        print(
            f"{self.transaction_id}: "
            f"{self.card_id}, "
            f"{self.amount}, "
            f"{self.amount_paid}, "
            f"{self.transaction_type}, "
            f"{self.fraud_flag}"
        )