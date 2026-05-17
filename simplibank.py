"""
SimpliBank Online Banking System — Core Module
CS 311 Software Quality Assurance and Testing
"""

import hashlib
import secrets
import time


# ─── Custom Exceptions ────────────────────────────────────────────────────────

class InsufficientFundsError(Exception):
    pass

class InvalidInputError(Exception):
    pass

class AuthenticationError(Exception):
    pass

class AccountLockedError(Exception):
    pass


# ─── Account ──────────────────────────────────────────────────────────────────

class Account:
    def __init__(self, owner: str, initial_balance: float = 0.0):
        if initial_balance < 0:
            raise InvalidInputError("Initial balance cannot be negative.")
        self._owner = owner
        self._balance = initial_balance
        self._history = []  # list of dicts: {type, amount, timestamp}

    @property
    def owner(self):
        return self._owner

    @property
    def balance(self):
        return self._balance

    def deposit(self, amount: float):
        if amount <= 0:
            raise InvalidInputError("Deposit amount must be positive.")
        self._balance += amount
        self._history.append({"type": "deposit", "amount": amount, "timestamp": time.time()})

    def withdraw(self, amount: float):
        if amount <= 0:
            raise InvalidInputError("Withdrawal amount must be positive.")
        if amount > self._balance:
            raise InsufficientFundsError("Insufficient funds.")
        self._balance -= amount
        self._history.append({"type": "withdrawal", "amount": amount, "timestamp": time.time()})

    def get_transaction_history(self):
        return list(self._history)


# ─── UserAuth ─────────────────────────────────────────────────────────────────

class UserAuth:
    MAX_FAILED_ATTEMPTS = 5

    def __init__(self):
        self._users = {}          # username -> hashed password
        self._sessions = {}       # token -> username
        self._failed_attempts = {}  # username -> count
        self._locked = set()      # locked usernames

    @staticmethod
    def _hash(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def register(self, username: str, password: str):
        if username in self._users:
            raise InvalidInputError(f"Username '{username}' already exists.")
        if len(password) < 8:
            raise InvalidInputError("Password must be at least 8 characters.")
        self._users[username] = self._hash(password)
        self._failed_attempts[username] = 0

    def login(self, username: str, password: str) -> str:
        if username not in self._users:
            raise AuthenticationError("Invalid credentials.")
        if username in self._locked:
            raise AccountLockedError(f"Account '{username}' is locked.")
        if self._users[username] != self._hash(password):
            self._failed_attempts[username] = self._failed_attempts.get(username, 0) + 1
            if self._failed_attempts[username] >= self.MAX_FAILED_ATTEMPTS:
                self._locked.add(username)
                raise AccountLockedError(f"Account '{username}' locked after too many failures.")
            raise AuthenticationError("Invalid credentials.")
        self._failed_attempts[username] = 0
        token = secrets.token_hex(16)
        self._sessions[token] = username
        return token

    def logout(self, token: str):
        self._sessions.pop(token, None)

    def is_authenticated(self, token: str) -> bool:
        return token in self._sessions

    def get_username(self, token: str) -> str:
        if token not in self._sessions:
            raise AuthenticationError("Invalid or expired token.")
        return self._sessions[token]

    def get_stored_password_hash(self, username: str) -> str:
        return self._users.get(username)


# ─── Bank ─────────────────────────────────────────────────────────────────────

class Bank:
    def __init__(self):
        self._auth = UserAuth()
        self._accounts = {}   # username -> Account

    def register_user(self, username: str, password: str, initial_balance: float = 0.0):
        self._auth.register(username, password)
        self._accounts[username] = Account(username, initial_balance)

    def login(self, username: str, password: str) -> str:
        return self._auth.login(username, password)

    def logout(self, token: str):
        self._auth.logout(token)

    def _require_auth(self, token: str) -> str:
        if not self._auth.is_authenticated(token):
            raise AuthenticationError("Invalid or expired token.")
        return self._auth.get_username(token)

    def get_balance(self, token: str) -> float:
        username = self._require_auth(token)
        return self._accounts[username].balance

    def deposit(self, token: str, amount: float):
        username = self._require_auth(token)
        self._accounts[username].deposit(amount)

    def withdraw(self, token: str, amount: float):
        username = self._require_auth(token)
        self._accounts[username].withdraw(amount)

    def transfer(self, sender_token: str, recipient_username: str, amount: float):
        sender = self._require_auth(sender_token)
        if recipient_username not in self._accounts:
            raise InvalidInputError(f"Recipient '{recipient_username}' not found.")
        self._accounts[sender].withdraw(amount)
        self._accounts[recipient_username].deposit(amount)

    def get_transaction_history(self, token: str):
        username = self._require_auth(token)
        return self._accounts[username].get_transaction_history()

    def get_account(self, username: str) -> Account:
        """Direct account access (for testing purposes)."""
        return self._accounts.get(username)

    def get_auth(self) -> UserAuth:
        return self._auth
