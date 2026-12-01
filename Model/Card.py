class Card():
    cards = ["Credit","Debit"]
    def __init__(self, card_id, customer_id, card_type):

        if (len(card_id)==16 and card_id.isnumeric()):
            self.__card_id = card_id
        self.__customer_id = customer_id
        if (card_type in self.cards):
            self.__card_type = card_type

    #### Methods

    @property
    def card_type(self):
        return self.__card_type
    
    @card_type.setter
    def card_type(self, card_type):
        if (card_type in self.cards):
            self.__card_type = card_type

    @property
    def card_id(self):
        return self.__card_id
    
    @card_id.setter
    def card_id(self, card_id):
        if (len(card_id)==16 and card_id.isnumeric()):
            self.__card_id = card_id

    @property
    def customer_id(self):
        return self.__customer_id
    
    @customer_id.setter
    def customer_id(self, customer_id):
            self.__customer_id = customer_id

    def print_card(self):
        print(f"{self.customer_id}: {self.card_id}, {self.card_type}")

card = Card("1234567890123456","1001","Credit")
card.print_card()