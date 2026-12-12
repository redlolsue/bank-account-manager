"""saves and loads accounts.csv and transactions.csv"""

import csv
import os
from datetime import datetime
from pathlib import Path

from accounts import Account, SavingAccount


class StorageError(Exception):
    """error when a file cant be read or saved"""


class BankStorage:
    """reads and writes the csv files"""

    ACCOUNT_FIELDS: list[str] = ["account_number", "account_type", "first_name", "last_name",
                                 "pin_hash", "balance", "deposit_count"]
    TRANSACTION_FIELDS: list[str] = ["timestamp", "account_number", "transaction_type", "amount", "balance_after"]
    TIMESTAMP_FORMAT: str = "%Y-%m-%d %H:%M:%S"

    def __init__(self, data_folder: Path) -> None:
        """sets up the file paths and makes the data folder if its not there"""
        self.__accounts_file = data_folder / "accounts.csv"
        self.__transactions_file = data_folder / "transactions.csv"
        self.__skipped_rows = 0
        try:
            data_folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            raise StorageError(f"Could not create the data folder:\n{data_folder}\n\n{error}") from error

    def get_skipped_rows(self) -> int:
        """how many broken rows got skipped last load"""
        return self.__skipped_rows

    def load_accounts(self) -> dict[str, Account]:
        """loads all accounts by account number, broken rows get skipped so it doesnt crash"""
        self.__skipped_rows = 0
        accounts: dict[str, Account] = {}
        if not self.__accounts_file.exists():
            return accounts
        try:
            with self.__accounts_file.open("r", newline="", encoding="utf-8") as accounts_csv:
                for row in csv.DictReader(accounts_csv):
                    try:
                        account = self.__account_from_row(row)
                        accounts[account.get_account_number()] = account
                    except (KeyError, ValueError, TypeError):
                        self.__skipped_rows += 1
        except (OSError, csv.Error) as error:
            raise StorageError(f"Could not read the accounts file:\n{self.__accounts_file}\n\n{error}") from error
        return accounts

    def save_accounts(self, accounts: list[Account]) -> None:
        """saves every account, writes a temp file first then swaps it so the file never gets half saved"""
        temporary_file = self.__accounts_file.with_suffix(".tmp")
        try:
            with temporary_file.open("w", newline="", encoding="utf-8") as accounts_csv:
                writer = csv.DictWriter(accounts_csv, fieldnames=self.ACCOUNT_FIELDS)
                writer.writeheader()
                for account in accounts:
                    writer.writerow(self.__row_from_account(account))
            os.replace(temporary_file, self.__accounts_file)
        except OSError as error:
            raise StorageError(f"Could not save the accounts file:\n{self.__accounts_file}\n\n{error}") from error

    def record_transaction(self, account: Account, transaction_type: str, amount: float) -> None:
        """adds 1 transaction to the end of transactions.csv"""
        is_new_file = not self.__transactions_file.exists()
        try:
            with self.__transactions_file.open("a", newline="", encoding="utf-8") as transactions_csv:
                writer = csv.DictWriter(transactions_csv, fieldnames=self.TRANSACTION_FIELDS)
                if is_new_file:
                    writer.writeheader()
                writer.writerow({
                    "timestamp": datetime.now().strftime(self.TIMESTAMP_FORMAT),
                    "account_number": account.get_account_number(),
                    "transaction_type": transaction_type,
                    "amount": f"{amount:.2f}",
                    "balance_after": f"{account.get_balance():.2f}",
                })
        except OSError as error:
            raise StorageError(f"Could not save the transaction history:\n{self.__transactions_file}\n\n{error}") from error

    def load_transactions(self, account_number: str, limit: int = 10) -> list[dict[str, str]]:
        """gets the newest transactions for one account, newest first"""
        if not self.__transactions_file.exists():
            return []
        try:
            with self.__transactions_file.open("r", newline="", encoding="utf-8") as transactions_csv:
                matches = [row for row in csv.DictReader(transactions_csv)
                           if row.get("account_number") == account_number]
        except (OSError, csv.Error) as error:
            raise StorageError(f"Could not read the transaction history:\n{self.__transactions_file}\n\n{error}") from error
        return list(reversed(matches))[:limit]

    @staticmethod
    def __account_from_row(row: dict[str, str]) -> Account:
        """turns a csv row into an Account or SavingAccount, raises error if row is bad"""
        account_number = row["account_number"].strip()
        if not (account_number.isdigit() and len(account_number) == 6):
            raise ValueError(f"Bad account number: {account_number!r}")
        details = (account_number, row["first_name"], row["last_name"], row["pin_hash"])
        balance = float(row["balance"])
        if row["account_type"] == SavingAccount.ACCOUNT_TYPE:
            return SavingAccount(*details, balance=balance, deposit_count=int(row["deposit_count"] or 0))
        if row["account_type"] == Account.ACCOUNT_TYPE:
            return Account(*details, balance=balance)
        raise ValueError(f"Unknown account type: {row['account_type']!r}")

    @staticmethod
    def __row_from_account(account: Account) -> dict[str, str]:
        """turns an account into a csv row"""
        deposit_count = account.get_deposit_count() if isinstance(account, SavingAccount) else 0
        return {
            "account_number": account.get_account_number(),
            "account_type": account.get_account_type(),
            "first_name": account.get_first_name(),
            "last_name": account.get_last_name(),
            "pin_hash": account.get_pin_hash(),
            "balance": f"{account.get_balance():.2f}",
            "deposit_count": str(deposit_count),
        }
