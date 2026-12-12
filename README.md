# Bank Account Manager

bank app made with pyqt6 and qt designer, its lab 9 (Account and SavingAccount) but with a gui and saving to files

## features
- sign in with first name last name and 4 digit pin, pin is hidden
- make new checking or savings accounts
- deposit and withdraw, shows balance and recent transactions
- savings has $100 minimum and gets 2% interest every 5th deposit
- saves to data/accounts.csv and data/transactions.csv
- pins are hashed so the real pin isnt saved
- 3 wrong pins locks the account till you restart
- green messages for good stuff red for errors blue for info
- window cant be resized

## whats different from lab 9
- has a gui instead of just printing
- accounts get saved and loaded from csv
- accounts have account number first and last name and a pin
- SavingAccount only overrides deposit, the minimum stuff is inherited from Account using MINIMUM
- all input gets checked and tells you whats wrong
- get_bank_total is in the Bank class and shows on the sign in page

## how to run
```
pip install -r requirements.txt
python main.py
```
need python 3.10 or newer

demo accounts:
- Jet Black pin 2468 (checking)
- Jane Doe pin 1357 (savings)

## validation
- names cant be empty, letters spaces - and ' only, max 30
- pin has to be 4 digits, new pins have to match and cant be 1111 or 1234 etc
- amounts have to be a number over 0 with max 2 decimals, max $10,000
- savings needs at least $100 to open and has to keep $100
- cant withdraw more then you have

## files
- main.py - starts the app
- accounts.py - Account and SavingAccount
- bank.py - Bank class, sign in deposits withdraws
- bank_storage.py - reads and writes the csv files
- pin_security.py - pin hashing
- validation.py - checks input
- bank_window.ui - qt designer layout
- bank_window_ui.py - made from the .ui with pyuic6 dont edit it
- bank_window.py - gui logic
- data/ - the csv files
- test_bank_app.py - pytest tests

if you change the .ui in qt designer run `pyuic6 bank_window.ui -o bank_window_ui.py`

tests: `python -m pytest`
