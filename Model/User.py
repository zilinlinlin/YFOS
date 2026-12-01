class User:
    roles = {"Admin", "CityDirector", "Manager", "Customer"}

    def __init__(self, username, password, role, city=None, assigned_customers=None):
        if role not in self.roles:
            raise ValueError(f"Invalid role. Choose one of: {', '.join(self.roles)}")
        self.__username = username
        self.__password = password
        self.__role = role
        # CityDirector: the city they manage. Manager: customer IDs they handle.
        self.city = city
        self.assigned_customers = list(assigned_customers or [])

    @property
    def username(self):
        return self.__username

    @username.setter
    def username(self, username):
        self.__username = username

    @property
    def password(self):
        return self.__password

    @password.setter
    def password(self, password):
        self.__password = password

    @property
    def role(self):
        return self.__role

    @role.setter
    def role(self, role):
        if role not in self.roles:
            raise ValueError(f"Invalid role. Choose one of: {', '.join(self.roles)}")
        self.__role = role