"""account classes from lab 9 but better, SavingAccount inherits from Account
all the data is private so you have to use the getters"""

from pin_security import verify_pin


class Account:
    """normal checking account for 1 customer"""

    ACCOUNT_TYPE: str = "Checking"
    MINIMUM: float = 0.0

    def __init__(self, account_number: str, first_name: str, last_name: str,
                 pin_hash: str, balance: float = 0.0) -> None:
        """makes the account, pin_hash is the hashed pin not the real pin
        balance cant go under the minimum"""
        self.__account_number = account_number
        self.__first_name = first_name
        self.__last_name = last_name
        self.__pin_hash = pin_hash
        self.__account_balance = 0.0
        self.set_balance(balance)

    def deposit(self, amount: float) -> bool:
        """adds money returns True if it worked, False if amount is 0 or negative"""
        if amount <= 0:
            return False
        self.set_balance(self.get_balance() + amount)
        return True

    def withdraw(self, amount: float) -> bool:
        """takes money out, returns False if its to much or under 0"""
        if amount <= 0 or round(self.get_balance() - amount, 2) < self.MINIMUM:
            return False
        self.set_balance(self.get_balance() - amount)
        return True

    def check_pin(self, pin: str) -> bool:
        """checks the pin they typed against the saved hash"""
        return verify_pin(pin, self.__pin_hash)

    def get_account_number(self) -> str:
        """returns account number"""
        return self.__account_number

    def get_first_name(self) -> str:
        """returns first name"""
        return self.__first_name

    def get_last_name(self) -> str:
        """returns last name"""
        return self.__last_name

    def get_name(self) -> str:
        """returns full name"""
        return f"{self.__first_name} {self.__last_name}"

    def get_pin_hash(self) -> str:
        """returns pin hash so storage can save it"""
        return self.__pin_hash

    def get_balance(self) -> float:
        """returns balance"""
        return self.__account_balance

    def get_account_type(self) -> str:
        """returns Checking or Savings"""
        return self.ACCOUNT_TYPE

    def set_balance(self, value: float) -> None:
        """sets balance rounded to cents, wont go under MINIMUM"""
        self.__account_balance = round(max(value, self.MINIMUM), 2)

    def __str__(self) -> str:
        """account info same format as lab 9"""
        return f"Account name = {self.get_name()}, Account balance = {self.get_balance():.2f}"


class SavingAccount(Account):
    """savings account, has $100 minimum and gets 2% interest every 5 deposits"""

    ACCOUNT_TYPE: str = "Savings"
    MINIMUM: float = 100.0
    RATE: float = 0.02
    DEPOSITS_PER_INTEREST: int = 5

    def __init__(self, account_number: str, first_name: str, last_name: str,
                 pin_hash: str, balance: float = MINIMUM, deposit_count: int = 0) -> None:
        """makes savings account, deposit_count is for when its loaded from the file"""
        super().__init__(account_number, first_name, last_name, pin_hash, balance)
        self.__deposit_count = max(deposit_count, 0)

    def apply_interest(self) -> float:
        """adds the interest and returns how much it was"""
        interest = round(self.get_balance() * self.RATE, 2)
        self.set_balance(self.get_balance() + interest)
        return interest

    def deposit(self, amount: float) -> bool:
        """deposit but every 5th one gets interest"""
        if not super().deposit(amount):
            return False
        self.__deposit_count += 1
        if self.__deposit_count % self.DEPOSITS_PER_INTEREST == 0:
            self.apply_interest()
        return True

    def get_deposit_count(self) -> int:
        """returns number of deposits"""
        return self.__deposit_count

    def get_deposits_until_interest(self) -> int:
        """how many more deposits till interest"""
        return self.DEPOSITS_PER_INTEREST - self.__deposit_count % self.DEPOSITS_PER_INTEREST

    def __str__(self) -> str:
        """same as lab 9 with SAVING ACCOUNT in front"""
        return f"SAVING ACCOUNT: {super().__str__()}"
