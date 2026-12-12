"""gui logic for the bank app, layout is in bank_window.ui (qt designer) and pyuic6 makes bank_window_ui.py
messages are green for good red for errors blue for info"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QLabel, QMainWindow, QMessageBox, QTableWidgetItem

from accounts import Account, SavingAccount
from bank import AuthenticationError, Bank, TransactionError
from bank_storage import StorageError
from bank_window_ui import Ui_BankWindow
from validation import ValidationError, validate_amount, validate_name, validate_new_pin, validate_pin


class BankWindow(QMainWindow, Ui_BankWindow):
    """main window, has 3 pages sign in, open account and dashboard"""

    SUCCESS_COLOR: str = "#1b7f3b"
    ERROR_COLOR: str = "#c62828"
    INFO_COLOR: str = "#1f4e9c"
    WARNING_COLOR: str = "#b26a00"

    SIGN_IN_PAGE: int = 0
    OPEN_ACCOUNT_PAGE: int = 1
    DASHBOARD_PAGE: int = 2

    def __init__(self, bank: Bank) -> None:
        """sets up the window from the designer file and connects everything"""
        super().__init__()
        self.setupUi(self)
        self.setFixedSize(self.size())

        self.__bank = bank
        self.__current_account: Account | None = None

        self.__connect_signals()
        self.__configure_transaction_table()
        self.update_account_type_hint()
        self.show_sign_in_page()

        skipped_rows = bank.get_skipped_rows()
        if skipped_rows:
            self.show_message(self.label_sign_in_message,
                              f"Warning: {skipped_rows} damaged row(s) in accounts.csv were skipped.",
                              self.WARNING_COLOR)

    def __connect_signals(self) -> None:
        """connects buttons and enter key to the handlers"""
        self.button_sign_in.clicked.connect(self.handle_sign_in)
        self.line_sign_in_pin.returnPressed.connect(self.handle_sign_in)
        self.button_open_account_page.clicked.connect(self.show_open_account_page)

        self.radio_savings.toggled.connect(self.update_account_type_hint)
        self.button_create_account.clicked.connect(self.handle_open_account)
        self.line_opening_deposit.returnPressed.connect(self.handle_open_account)
        self.button_back_to_login.clicked.connect(self.show_sign_in_page)

        self.button_enter.clicked.connect(self.handle_transaction)
        self.line_amount.returnPressed.connect(self.handle_transaction)
        self.button_sign_out.clicked.connect(self.handle_sign_out)

    def __configure_transaction_table(self) -> None:
        """column sizes and row height for the transactions table"""
        for column, width in enumerate((120, 105, 85)):
            self.table_transactions.setColumnWidth(column, width)
        self.table_transactions.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.table_transactions.verticalHeader().setDefaultSectionSize(24)

    # messages

    def show_message(self, label: QLabel, text: str, color: str) -> None:
        """puts a colored message in a label"""
        label.setStyleSheet(f"color: {color}; font-weight: bold;")
        label.setText(text)

    def show_storage_error(self, error: StorageError) -> None:
        """popup when a file cant be read or saved"""
        QMessageBox.critical(self, "File error", f"{error}\n\nYour last change was not saved.")

    # switching pages

    def show_sign_in_page(self) -> None:
        """goes to sign in page and updates the bank total at the bottom"""
        account_count = self.__bank.get_account_count()
        self.label_bank_summary.setText(
            f"{account_count} account(s) on file  |  ${self.__bank.get_bank_total():,.2f} held by the bank")
        self.label_open_message.clear()
        self.stacked_pages.setCurrentIndex(self.SIGN_IN_PAGE)
        self.line_sign_in_first.setFocus()

    def show_open_account_page(self) -> None:
        """goes to open account page with empty boxes"""
        self.__clear_open_account_fields()
        self.label_sign_in_message.clear()
        self.stacked_pages.setCurrentIndex(self.OPEN_ACCOUNT_PAGE)
        self.line_open_first.setFocus()

    def show_dashboard_page(self) -> None:
        """goes to the dashboard for whoever signed in"""
        self.radio_deposit.setChecked(True)
        self.line_amount.clear()
        self.label_dashboard_message.clear()
        self.refresh_dashboard()
        self.stacked_pages.setCurrentIndex(self.DASHBOARD_PAGE)
        self.line_amount.setFocus()

    def update_account_type_hint(self) -> None:
        """shows the rules for checking or savings depending whats picked"""
        if self.radio_savings.isChecked():
            self.label_account_type_hint.setText(
                f"Savings: opening deposit of at least ${SavingAccount.MINIMUM:.2f}, which must stay in the "
                f"account. Earns {SavingAccount.RATE:.0%} interest on every "
                f"{SavingAccount.DEPOSITS_PER_INTEREST}th deposit.")
        else:
            self.label_account_type_hint.setText("Checking: no minimum balance. The opening deposit is optional.")

    # button handlers

    def handle_sign_in(self) -> None:
        """checks the sign in boxes and opens dashboard if name and pin are right"""
        try:
            first_name = validate_name(self.line_sign_in_first.text(), "First name")
            last_name = validate_name(self.line_sign_in_last.text(), "Last name")
            pin = validate_pin(self.line_sign_in_pin.text())
            account = self.__bank.sign_in(first_name, last_name, pin)
        except (ValidationError, AuthenticationError) as error:
            self.line_sign_in_pin.clear()
            self.show_message(self.label_sign_in_message, str(error), self.ERROR_COLOR)
            return

        self.__current_account = account
        self.line_sign_in_first.clear()
        self.line_sign_in_last.clear()
        self.line_sign_in_pin.clear()
        self.label_sign_in_message.clear()
        self.show_dashboard_page()

    def handle_open_account(self) -> None:
        """checks the open account boxes and makes the account"""
        account_type = SavingAccount.ACCOUNT_TYPE if self.radio_savings.isChecked() else Account.ACCOUNT_TYPE
        try:
            first_name = validate_name(self.line_open_first.text(), "First name")
            last_name = validate_name(self.line_open_last.text(), "Last name")
            pin = validate_new_pin(self.line_open_pin.text(), self.line_open_confirm_pin.text())
            opening_deposit = validate_amount(self.line_opening_deposit.text(), allow_zero=True)
            account = self.__bank.open_account(first_name, last_name, pin, account_type, opening_deposit)
        except ValidationError as error:
            self.show_message(self.label_open_message, str(error), self.ERROR_COLOR)
            return
        except StorageError as error:
            self.show_storage_error(error)
            return

        self.show_sign_in_page()
        self.line_sign_in_first.setText(account.get_first_name())
        self.line_sign_in_last.setText(account.get_last_name())
        self.line_sign_in_pin.setFocus()
        self.show_message(self.label_sign_in_message,
                          f"{account.get_account_type()} account #{account.get_account_number()} created! "
                          f"Enter your new PIN to sign in.",
                          self.SUCCESS_COLOR)

    def handle_transaction(self) -> None:
        """does the deposit or withdraw thats picked"""
        account = self.__current_account
        if account is None:
            self.show_sign_in_page()
            return
        try:
            amount = validate_amount(self.line_amount.text())
            if self.radio_deposit.isChecked():
                interest = self.__bank.deposit(account, amount)
                message = f"Deposited ${amount:,.2f}."
                if interest > 0:
                    message += f" You earned ${interest:,.2f} in interest!"
            else:
                self.__bank.withdraw(account, amount)
                message = f"Withdrew ${amount:,.2f}."
        except (ValidationError, TransactionError) as error:
            self.show_message(self.label_dashboard_message, str(error), self.ERROR_COLOR)
            return
        except StorageError as error:
            self.show_storage_error(error)
            self.refresh_dashboard()
            return

        self.line_amount.clear()
        self.refresh_dashboard()
        self.show_message(self.label_dashboard_message, message, self.SUCCESS_COLOR)

    def handle_sign_out(self) -> None:
        """signs out and goes back to sign in page"""
        self.__current_account = None
        self.line_amount.clear()
        self.table_transactions.setRowCount(0)
        self.show_sign_in_page()
        self.show_message(self.label_sign_in_message, "You have been signed out.", self.INFO_COLOR)

    # dashboard

    def refresh_dashboard(self) -> None:
        """updates the balance, account info and transactions table"""
        account = self.__current_account
        if account is None:
            return
        self.label_welcome.setText(f"Welcome, {account.get_name()}!")
        self.label_account_details.setText(
            f"{account.get_account_type()} account #{account.get_account_number()}")
        self.label_balance.setText(f"${account.get_balance():,.2f}")

        if isinstance(account, SavingAccount):
            deposits_left = account.get_deposits_until_interest()
            self.label_interest_info.setText(
                f"{deposits_left} more deposit(s) until you earn {SavingAccount.RATE:.0%} interest")
        else:
            self.label_interest_info.setText("No minimum balance")
        self.show_message(self.label_interest_info, self.label_interest_info.text(), self.INFO_COLOR)

        try:
            transactions = self.__bank.get_recent_transactions(account)
        except StorageError:
            transactions = []
            self.show_message(self.label_dashboard_message,
                              "Transaction history could not be loaded.", self.WARNING_COLOR)
        self.__fill_transaction_table(transactions)

    def __fill_transaction_table(self, transactions: list[dict[str, str]]) -> None:
        """fills the table, withdraws are red and money in is green"""
        self.table_transactions.setRowCount(len(transactions))
        for row_index, transaction in enumerate(transactions):
            is_withdrawal = transaction.get("transaction_type") == "Withdrawal"
            sign = "-" if is_withdrawal else "+"
            amount_text = f"{sign}${float(transaction.get('amount') or 0):,.2f}"
            balance_text = f"${float(transaction.get('balance_after') or 0):,.2f}"
            cells = (transaction.get("timestamp", "")[:16], transaction.get("transaction_type", ""),
                     amount_text, balance_text)
            for column_index, text in enumerate(cells):
                item = QTableWidgetItem(text)
                if column_index >= 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if column_index == 2:
                    item.setForeground(QColor(self.ERROR_COLOR if is_withdrawal else self.SUCCESS_COLOR))
                self.table_transactions.setItem(row_index, column_index, item)

    def __clear_open_account_fields(self) -> None:
        """clears the open account page"""
        for line_edit in (self.line_open_first, self.line_open_last, self.line_open_pin,
                          self.line_open_confirm_pin, self.line_opening_deposit):
            line_edit.clear()
        self.radio_checking.setChecked(True)
        self.label_open_message.clear()
