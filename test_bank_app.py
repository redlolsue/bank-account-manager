"""tests for the bank app, run with python -m pytest"""

from pathlib import Path

import pytest

from accounts import Account, SavingAccount
from bank import AuthenticationError, Bank, TransactionError
from bank_storage import BankStorage
from pin_security import hash_pin, verify_pin
from validation import ValidationError, validate_amount, validate_name, validate_new_pin, validate_pin

TEST_PIN_HASH = hash_pin("2468")


def make_account(balance: float = 0.0) -> Account:
    """checking account for testing"""
    return Account("111111", "John", "Smith", TEST_PIN_HASH, balance)


def make_saving_account() -> SavingAccount:
    """savings account for testing"""
    return SavingAccount("222222", "Jane", "Doe", TEST_PIN_HASH)


def test_account_matches_lab_9_output() -> None:
    """Account gives same results as lab 9 main.py"""
    account = make_account()
    assert str(account) == "Account name = John Smith, Account balance = 0.00"
    assert account.deposit(-20.50) is False
    assert account.deposit(0) is False
    assert account.deposit(50) is True
    assert account.withdraw(10.5) is True
    assert account.get_balance() == 39.50


def test_negative_opening_balance_becomes_zero() -> None:
    """negative balance turns into 0"""
    assert make_account(-300).get_balance() == 0


def test_withdraw_more_than_balance_fails() -> None:
    """cant withdraw more then the balance"""
    account = make_account(20)
    assert account.withdraw(20.01) is False
    assert account.get_balance() == 20


def test_saving_account_matches_lab_9_output() -> None:
    """SavingAccount gives same results as lab 9 main.py with the interest"""
    account = make_saving_account()
    assert str(account) == "SAVING ACCOUNT: Account name = Jane Doe, Account balance = 100.00"
    account.deposit(-20.50)
    account.deposit(0)
    account.deposit(50)
    account.withdraw(10)
    assert account.get_balance() == 140.00
    for amount in (50, 10.5, 5, 100):
        account.deposit(amount)
    assert account.get_balance() == 311.61
    assert account.withdraw(212) is False
    assert account.withdraw(211.61) is True
    assert account.get_balance() == 100.00


def test_saving_account_never_goes_below_minimum() -> None:
    """set_balance wont go under $100"""
    account = make_saving_account()
    account.set_balance(5)
    assert account.get_balance() == SavingAccount.MINIMUM


def test_pin_is_hashed_and_checked() -> None:
    """pin isnt saved as plain text but still can be checked"""
    assert "2468" not in TEST_PIN_HASH
    assert verify_pin("2468", TEST_PIN_HASH)
    assert not verify_pin("1111", TEST_PIN_HASH)
    assert not verify_pin("2468", "damaged-value")


@pytest.mark.parametrize("raw_text", ["", "   ", "J0hn", "Jo@n", "x" * 31])
def test_invalid_names_are_rejected(raw_text: str) -> None:
    """bad names get rejected"""
    with pytest.raises(ValidationError):
        validate_name(raw_text, "First name")


def test_valid_name_is_cleaned() -> None:
    """spaces removed and first letter capital"""
    assert validate_name("  o'brien ", "Last name") == "O'brien"


@pytest.mark.parametrize("raw_text", ["", "123", "12345", "12a4"])
def test_invalid_pins_are_rejected(raw_text: str) -> None:
    """pin has to be 4 digits"""
    with pytest.raises(ValidationError):
        validate_pin(raw_text)


def test_new_pin_rules() -> None:
    """new pins have to match and not be to easy"""
    assert validate_new_pin("2468", "2468") == "2468"
    for pin, confirmation in (("1111", "1111"), ("1234", "1234"), ("2468", "2469")):
        with pytest.raises(ValidationError):
            validate_new_pin(pin, confirmation)


@pytest.mark.parametrize("raw_text", ["", "abc", "-5", "0", "12.345", "10000.01", "1e5"])
def test_invalid_amounts_are_rejected(raw_text: str) -> None:
    """bad amounts get rejected"""
    with pytest.raises(ValidationError):
        validate_amount(raw_text)


def test_valid_amounts_are_parsed() -> None:
    """$ and commas are ok"""
    assert validate_amount("$1,250.5") == 1250.50
    assert validate_amount("", allow_zero=True) == 0.0


def test_bank_saves_and_reloads_accounts(tmp_path: Path) -> None:
    """accounts are still there after restarting cause they save to csv"""
    bank = Bank(BankStorage(tmp_path))
    account = bank.open_account("Jane", "Doe", "2468", SavingAccount.ACCOUNT_TYPE, 150)
    bank.deposit(account, 25)

    reloaded_bank = Bank(BankStorage(tmp_path))
    reloaded = reloaded_bank.sign_in("jane", "DOE", "2468")
    assert isinstance(reloaded, SavingAccount)
    assert reloaded.get_balance() == 175.00
    assert reloaded.get_deposit_count() == 1
    assert len(reloaded_bank.get_recent_transactions(reloaded)) == 2


def test_bank_rejects_duplicate_names_and_small_savings(tmp_path: Path) -> None:
    """only 1 account per person and savings needs $100"""
    bank = Bank(BankStorage(tmp_path))
    bank.open_account("John", "Smith", "2468", Account.ACCOUNT_TYPE, 0)
    with pytest.raises(ValidationError):
        bank.open_account("john", "smith", "1357", Account.ACCOUNT_TYPE, 0)
    with pytest.raises(ValidationError):
        bank.open_account("Amy", "Lee", "1357", SavingAccount.ACCOUNT_TYPE, 99.99)


def test_bank_locks_account_after_three_wrong_pins(tmp_path: Path) -> None:
    """3 wrong pins locks it even if the right pin is typed after"""
    bank = Bank(BankStorage(tmp_path))
    bank.open_account("John", "Smith", "2468", Account.ACCOUNT_TYPE, 0)
    for _ in range(3):
        with pytest.raises(AuthenticationError):
            bank.sign_in("John", "Smith", "0000")
    with pytest.raises(AuthenticationError, match="locked"):
        bank.sign_in("John", "Smith", "2468")


def test_bank_withdraw_errors_explain_the_limit(tmp_path: Path) -> None:
    """failed withdraw says how much you can take out"""
    bank = Bank(BankStorage(tmp_path))
    savings = bank.open_account("Jane", "Doe", "2468", SavingAccount.ACCOUNT_TYPE, 150)
    with pytest.raises(TransactionError, match=r"\$50.00"):
        bank.withdraw(savings, 60)
    assert savings.get_balance() == 150


def test_damaged_rows_are_skipped(tmp_path: Path) -> None:
    """broken row in accounts.csv gets skipped not crash"""
    (tmp_path / "accounts.csv").write_text(
        "account_number,account_type,first_name,last_name,pin_hash,balance,deposit_count\n"
        f"123456,Checking,John,Smith,{TEST_PIN_HASH},12.50,0\n"
        "999,Checking,Bad,Row,x,not-a-number,0\n",
        encoding="utf-8",
    )
    bank = Bank(BankStorage(tmp_path))
    assert bank.get_account_count() == 1
    assert bank.get_skipped_rows() == 1
