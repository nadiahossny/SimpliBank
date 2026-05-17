"""
SECTION 4 — Security Validation Testing
CS 311 Software Quality Assurance and Testing
SimpliBank Project

Q10: Written answer — three common security vulnerabilities
Q11: Security tests
Q12: Identify flaw in login() and provide fixed implementation
"""

import hashlib
import secrets
import unittest

from simplibank import (
    Bank, UserAuth,
    AuthenticationError, AccountLockedError, InvalidInputError
)

# ─────────────────────────────────────────────────────────────────────────────
# Q10 ANSWER (written)
# ─────────────────────────────────────────────────────────────────────────────
"""
Q10: List three common security vulnerabilities that could affect an online
     banking system. For each, describe how you would test for it.

1. PLAINTEXT / WEAKLY HASHED PASSWORD STORAGE
   Risk: If an attacker gains access to the user database (e.g., via SQL
         injection or a data breach), plaintext passwords expose every account
         immediately. Weak hashes (MD5, SHA-1 without salt) can be reversed via
         rainbow tables.
   How to test:
     - Retrieve the stored credential for a registered user and assert it is NOT
       equal to the original plaintext password.
     - Confirm the stored value has a length consistent with a strong hash
       (e.g., 64 hex chars for SHA-256).
     - Attempt to register with a known plaintext and verify the stored hash
       changes if you alter the password by one character.

2. BRUTE-FORCE / CREDENTIAL-STUFFING ATTACKS
   Risk: An automated attacker can try thousands of passwords per second until
         the correct one is found, especially if there is no lockout or rate
         limiting.
   How to test:
     - Programmatically attempt login with the same account using wrong
       passwords N times (where N equals the lockout threshold, e.g., 5).
     - After the Nth failed attempt, verify that even a correct password is
       rejected (AccountLockedError or similar).
     - Confirm the lock persists across separate login call sequences.

3. SESSION TOKEN HIJACKING / REUSE AFTER LOGOUT
   Risk: If a session token remains valid after the user has logged out, an
         attacker who has intercepted the token (e.g., via XSS or network
         sniffing) can continue acting on the user's behalf indefinitely.
   How to test:
     - Login to obtain a valid token; record it.
     - Logout.
     - Attempt to use the recorded token to perform a privileged operation
       (e.g., get_balance, transfer).
     - Assert that AuthenticationError is raised, confirming the token has been
       invalidated server-side and cannot be replayed.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Q11 — Security Tests
# ─────────────────────────────────────────────────────────────────────────────

class TestGetBalanceWithoutToken(unittest.TestCase):
    """Q11(i) — get_balance() without a valid token raises AuthenticationError."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123")

    def test_no_token_raises_authentication_error(self):
        with self.assertRaises(AuthenticationError):
            self.bank.get_balance("not_a_real_token")

    def test_empty_token_raises_authentication_error(self):
        with self.assertRaises(AuthenticationError):
            self.bank.get_balance("")

    def test_none_string_token_raises_authentication_error(self):
        with self.assertRaises(AuthenticationError):
            self.bank.get_balance("None")


class TestBruteForceAccountLockout(unittest.TestCase):
    """Q11(ii) — After 5 failed login attempts, account is locked even with correct password."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123")

    def test_account_locked_after_five_failures(self):
        # Make 5 failed login attempts
        for _ in range(5):
            try:
                self.bank.login("alice", "wrongpassword!")
            except (AuthenticationError, AccountLockedError):
                pass

        # Now even the correct password must be rejected
        with self.assertRaises((AuthenticationError, AccountLockedError)):
            self.bank.login("alice", "alicepass123")

    def test_four_failures_still_allow_correct_login(self):
        # 4 failures should NOT yet lock the account
        for _ in range(4):
            try:
                self.bank.login("alice", "wrongpassword!")
            except AuthenticationError:
                pass

        # 5th attempt with correct password should succeed
        token = self.bank.login("alice", "alicepass123")
        self.assertTrue(len(token) > 0)


class TestLoggedOutTokenCannotTransfer(unittest.TestCase):
    """Q11(iii) — A logged-out token cannot be used to perform a transfer."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123", initial_balance=500.0)
        self.bank.register_user("bob", "bobpass123", initial_balance=0.0)

    def test_logged_out_token_cannot_transfer(self):
        token = self.bank.login("alice", "alicepass123")
        self.bank.logout(token)

        with self.assertRaises(AuthenticationError):
            self.bank.transfer(token, "bob", 100.0)

    def test_balance_unchanged_after_rejected_transfer(self):
        token = self.bank.login("alice", "alicepass123")
        self.bank.logout(token)

        try:
            self.bank.transfer(token, "bob", 100.0)
        except AuthenticationError:
            pass

        # Re-login to check alice's balance is intact
        new_token = self.bank.login("alice", "alicepass123")
        self.assertEqual(self.bank.get_balance(new_token), 500.0)


class TestPasswordHashedStorage(unittest.TestCase):
    """Q11(iv) — Stored passwords are not equal to the plaintext password."""

    def setUp(self):
        self.auth = UserAuth()
        self.plaintext = "securepass99"
        self.auth.register("alice", self.plaintext)

    def test_stored_password_not_equal_to_plaintext(self):
        stored = self.auth.get_stored_password_hash("alice")
        self.assertNotEqual(stored, self.plaintext,
            "Stored password must not be the plaintext password.")

    def test_stored_password_looks_like_sha256_hash(self):
        stored = self.auth.get_stored_password_hash("alice")
        # SHA-256 hex digest is exactly 64 characters
        self.assertEqual(len(stored), 64,
            "Stored password should be a 64-character SHA-256 hex digest.")

    def test_different_passwords_produce_different_hashes(self):
        self.auth.register("bob", "differentpass99")
        hash_alice = self.auth.get_stored_password_hash("alice")
        hash_bob = self.auth.get_stored_password_hash("bob")
        self.assertNotEqual(hash_alice, hash_bob)


# ─────────────────────────────────────────────────────────────────────────────
# Q12 — Security Flaw Identification and Fix
# ─────────────────────────────────────────────────────────────────────────────
"""
Q12: Identify the flaw in the login() snippet and rewrite it to fix it.

ORIGINAL (FLAWED) CODE:
    def login(self, username, password):
        if username in self._users:
            if self._users[username] == password:   # <-- problem here
                token = secrets.token_hex(16)
                self._sessions[token] = username
                return token
        raise AuthenticationError('Invalid credentials.')

FLAW IDENTIFIED:
  self._users[username] == password

  The stored value in self._users is supposed to be a hashed password, but
  this comparison checks whether the stored hash equals the RAW plaintext
  password supplied by the user. This means:

  1. If passwords are stored in plaintext (no hashing at all), the entire
     database is compromised the moment anyone reads it.
  2. If passwords are stored as hashes but this comparison is used, NO user
     will ever be able to log in — the hash will never equal the plaintext.
  3. Either way, the login logic is incorrect and insecure.

  Additionally, there is no brute-force / lockout guard, so an attacker can
  try unlimited passwords.

FIX:
  Hash the supplied plaintext password before comparing it to the stored hash.
  Also add a failed-attempt counter and lockout mechanism.
"""


class FixedUserAuth:
    """
    Corrected UserAuth with:
      - Proper SHA-256 password hashing on registration AND login comparison.
      - Brute-force lockout after MAX_FAILED_ATTEMPTS consecutive failures.
    """
    MAX_FAILED_ATTEMPTS = 5

    def __init__(self):
        self._users = {}            # username -> sha256(password)
        self._sessions = {}         # token -> username
        self._failed_attempts = {}  # username -> int
        self._locked = set()        # locked usernames

    @staticmethod
    def _hash(password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def register(self, username: str, password: str):
        if username in self._users:
            raise InvalidInputError(f"Username '{username}' already exists.")
        if len(password) < 8:
            raise InvalidInputError("Password must be at least 8 characters.")
        # Store the HASH, never the plaintext
        self._users[username] = self._hash(password)
        self._failed_attempts[username] = 0

    def login(self, username: str, password: str) -> str:
        # 1. User must exist
        if username not in self._users:
            raise AuthenticationError("Invalid credentials.")

        # 2. Check lockout BEFORE comparing passwords
        if username in self._locked:
            raise AccountLockedError(f"Account '{username}' is locked.")

        # 3. Compare stored HASH against the HASH of the supplied password
        #    (FIX: was `self._users[username] == password`)
        if self._users[username] != self._hash(password):
            self._failed_attempts[username] = \
                self._failed_attempts.get(username, 0) + 1
            if self._failed_attempts[username] >= self.MAX_FAILED_ATTEMPTS:
                self._locked.add(username)
                raise AccountLockedError(
                    f"Account '{username}' locked after too many failed attempts."
                )
            raise AuthenticationError("Invalid credentials.")

        # 4. Successful login — reset counter and issue token
        self._failed_attempts[username] = 0
        token = secrets.token_hex(16)
        self._sessions[token] = username
        return token

    def logout(self, token: str):
        self._sessions.pop(token, None)

    def is_authenticated(self, token: str) -> bool:
        return token in self._sessions


class TestFixedLogin(unittest.TestCase):
    """Verify that the fixed login implementation is correct and secure."""

    def setUp(self):
        self.auth = FixedUserAuth()
        self.auth.register("alice", "alicepass123")

    def test_correct_password_returns_token(self):
        token = self.auth.login("alice", "alicepass123")
        self.assertTrue(len(token) > 0)

    def test_wrong_password_raises_authentication_error(self):
        with self.assertRaises(AuthenticationError):
            self.auth.login("alice", "wrongpassword!")

    def test_stored_password_is_hashed_not_plaintext(self):
        stored = self.auth._users["alice"]
        self.assertNotEqual(stored, "alicepass123")
        self.assertEqual(len(stored), 64)  # SHA-256 hex = 64 chars

    def test_lockout_after_five_failures(self):
        for _ in range(5):
            try:
                self.auth.login("alice", "badpassword!")
            except (AuthenticationError, AccountLockedError):
                pass
        with self.assertRaises((AuthenticationError, AccountLockedError)):
            self.auth.login("alice", "alicepass123")


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main(verbosity=2)
