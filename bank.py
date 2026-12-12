"""Bank class has the rules, the gui asks the bank to do stuff and the bank saves it"""

import secrets

from accounts import Account, SavingAccount
from bank_storage import BankStorage
from pin_security import hash_pin
from validation import ValidationError


class AuthenticationError(Exception):
    """error when someone cant sign in"""


class TransactionError(Exception):
    """error when a deposit or withdraw isnt allowed"""


class Bank:
    """holds all the accounts"""

    MAX_FAILED_ATTEMPTS: int = 3

    def __init__(self, storage: BankStorage) -> None:
        """loads accounts from the file"""
        self.__storage = storage
        self.__accounts: dict[str, Account] = storage.load_accounts()
        self.__failed_attempts: dict[str, int] = {}

    def get_account_count(self) -> int:
        """number of accounts"""
        return len(self.__accounts)

    def get_skipped_rows(self) -> int:
        """broken rows skipped when loading"""
        return self.__storage.get_skipped_rows()

    def get_bank_total(self) -> float:
        """total money in the bank (get_bank_total from lab 9)"""
        total = 0.0
        for account in self.__accounts.values():
            total += account.get_balance()
        return round(total, 2)

    def find_account(self, first_name: str, last_name: str) -> Account | None:
        """finds account by name, upper or lower case dont matter, None if not found"""
        wanted_name = self.__name_key(first_name, last_name)
        for account in self.__accounts.values():
            if self.__name_key(account.get_first_name(), account.get_last_name()) == wanted_name:
                return account
        return None

    def sign_in(self, first_name: str, last_name: str, pin: str) -> Account:
        """checks name and pin, 3 wrong pins locks it till the app restarts"""
        name_key = self.__name_key(first_name, last_name)
        account = self.find_account(first_name, last_name)
        if account is None:
            raise AuthenticationError("No account found with that name. Check the spelling or open a new account.")
        if self.__failed_attempts.get(name_key, 0) >= self.MAX_FAILED_ATTEMPTS:
            raise AuthenticationError("This account is locked after 3 wrong PINs. Restart the app to try again.")
        if not account.check_pin(pin):
            self.__failed_attempts[name_key] = self.__failed_attempts.get(name_key, 0) + 1
            attempts_left = self.MAX_FAILED_ATTEMPTS - self.__failed_attempts[name_key]
            if attempts_left == 0:
                raise AuthenticationError("Incorrect PIN. The account is now locked.")
            raise AuthenticationError(f"Incorrect PIN. {attempts_left} attempt(s) left.")
        self.__failed_attempts.pop(name_key, None)
        return account

    def open_account(self, first_name: str, last_name: str, pin: str,
                     account_type: str, opening_deposit: float) -> Account:
        """makes a new checking or savings account and saves it
        cant have 2 accounts with same name, savings needs $100"""
        if self.find_account(first_name, last_name) is not None:
            raise ValidationError(f"{first_name} {last_name} already has an account. Please sign in instead.")
        account_number = self.__new_account_number()
        pin_hash = hash_pin(pin)
        if account_type == SavingAccount.ACCOUNT_TYPE:
            if opening_deposit < SavingAccount.MINIMUM:
                raise ValidationError(f"Savings accounts need an opening deposit of at least ${SavingAccount.MINIMUM:.2f}.")
            account: Account = SavingAccount(account_number, first_name, last_name, pin_hash, opening_deposit)
        else:
            account = Account(account_number, first_name, last_name, pin_hash, opening_deposit)

        self.__accounts[account_number] = account
        try:
            self.__save()
        except Exception:
            del self.__accounts[account_number]
            raise
        if opening_deposit > 0:
            self.__storage.record_transaction(account, "Opening deposit", opening_deposit)
        return account

    def deposit(self, account: Account, amount: float) -> float:
        """deposits and saves, returns interest if they got any"""
        balance_before = account.get_balance()
        if not account.deposit(amount):
            raise TransactionError("Deposit amount must be greater than $0.00.")
        interest = round(account.get_balance() - balance_before - amount, 2)
        self.__save_or_roll_back(account, balance_before)
        self.__storage.record_transaction(account, "Deposit", amount)
        if interest > 0:
            self.__storage.record_transaction(account, "Interest", interest)
        return interest

    def withdraw(self, account: Account, amount: float) -> None:
        """withdraws and saves, error if not enough money"""
        balance_before = account.get_balance()
        if not account.withdraw(amount):
            available = max(balance_before - account.MINIMUM, 0.0)
            if account.MINIMUM > 0:
                raise TransactionError(f"Savings accounts must keep ${account.MINIMUM:.2f}. "
                                       f"You can withdraw up to ${available:,.2f}.")
            raise TransactionError(f"Insufficient funds. You can withdraw up to ${available:,.2f}.")
        self.__save_or_roll_back(account, balance_before)
        self.__storage.record_transaction(account, "Withdrawal", amount)

    def get_recent_transactions(self, account: Account, limit: int = 8) -> list[dict[str, str]]:
        """newest transactions for the account"""
        return self.__storage.load_transactions(account.get_account_number(), limit)

    def __save(self) -> None:
        """saves all accounts"""
        self.__storage.save_accounts(list(self.__accounts.values()))

    def __save_or_roll_back(self, account: Account, balance_before: float) -> None:
        """saves, if saving fails it puts the old balance back"""
        try:
            self.__save()
        except Exception:
            account.set_balance(balance_before)
            raise

    def __new_account_number(self) -> str:
        """random 6 digit account number thats not used yet"""
        while True:
            account_number = str(secrets.randbelow(900_000) + 100_000)
            if account_number not in self.__accounts:
                return account_number

    @staticmethod
    def __name_key(first_name: str, last_name: str) -> str:
        """lowercase name for comparing"""
        return f"{first_name.strip().casefold()} {last_name.strip().casefold()}"
