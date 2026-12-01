class Customer:
    def __init__(self, customer_id, name, surname, city, email, phone, password):
        self.__customer_id = customer_id
        self.__name = name
        self.__surname = surname
        self.__city = city
        self.__email = email
        self.__phone = phone
        self.__password = password

    @property
    def customer_id(self):
        return self.__customer_id

    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, name):
        self.__name = name

    @property
    def surname(self):
        return self.__surname

    @surname.setter
    def surname(self, surname):
        self.__surname = surname

    @property
    def city(self):
        return self.__city

    @city.setter
    def city(self, city):
        self.__city = city

    @property
    def email(self):
        return self.__email

    @email.setter
    def email(self, email):
        self.__email = email

    @property
    def phone(self):
        return self.__phone

    @phone.setter
    def phone(self, phone):
        self.__phone = phone

    @property
    def password(self):
        return self.__password

    @password.setter
    def password(self, password):
        self.__password = password

    def edit_details(self):
        detail_change = int(input(
            "Select detail to edit:\n"
            "1) Name\n"
            "2) Surname\n"
            "3) City\n"
            "4) Email\n"
            "5) Phone Number\n"
            "6) Password\n"
        ))

        new_detail = input("Enter new detail: ")

        match detail_change:
            case 1:
                self.name = new_detail
            case 2:
                self.surname = new_detail
            case 3:
                self.city = new_detail
            case 4:
                self.email = new_detail
            case 5:
                self.phone = new_detail
            case 6:
                self.password = new_detail
            case _:
                print("Invalid selection.")