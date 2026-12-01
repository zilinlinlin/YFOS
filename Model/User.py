class User:
    roles = {"Admin", "CityDirector", "Manager", "Customer"}

    def __init__(self, username, password, role):
        if role not in self.roles:
            raise ValueError(f"Invalid role. Choose one of: {', '.join(self.roles)}")
        self.__username = username
        self.__password = password
        self.__role = role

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
        if role not in self.v:
            raise ValueError(f"Invalid role. Choose one of: {', '.join(self.roles)}")
        self.__role = role