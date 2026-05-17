"""
SECTION 1 — Unit Testing
CS 311 Software Quality Assurance and Testing
SimpliBank Project

Q1: Written answer (see comments below)
Q2: Unit tests for Account class
Q3: Unit tests for UserAuth class
"""

import unittest
from simplibank import (
    Account, UserAuth,
    InsufficientFundsError, InvalidInputError, AuthenticationError
)

# ─────────────────────────────────────────────────────────────────────────────
# Q1 ANSWER (written)
# ─────────────────────────────────────────────────────────────────────────────
"""
Q1: What is the purpose of unit testing? Why is it important to test components
    in isolation?

Unit testing is the practice of verifying the smallest individual units of
software — typically a single function, method, or class — in complete
isolation from all other components.

PURPOSE:
  - Confirm that each unit behaves exactly as its specification requires.
  - Detect bugs early (during development, before integration), when they are
    cheapest to fix.
  - Serve as living documentation: a test suite describes what a unit is
    supposed to do.
  - Enable safe refactoring: if a change breaks a unit's contract, the
    corresponding test fails immediately.

WHY ISOLATION MATTERS:
  When a test exercises multiple components together, a failure could originate
  in any one of them, making diagnosis difficult. Isolation guarantees that:
    1. A failure in a unit test points directly to the unit under test.
    2. External dependencies (network, database, other classes) cannot
       introduce flaky or non-deterministic behaviour.
    3. Each unit can be verified before the pieces it depends on even exist
       (development can proceed in parallel).

  In the SimpliBank context, testing Account.deposit() in isolation means we
  know for certain that a balance error is in Account itself — not in UserAuth
  or Bank.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Q2 — Unit Tests for Account
# ─────────────────────────────────────────────────────────────────────────────

class TestAccountDeposit(unittest.TestCase):
    """Q2(i) — A deposit of 300.0 increases the balance correctly."""

    def setUp(self):
        self.account = Account("test_user", initial_balance=0.0)

    def test_deposit_increases_balance(self):
        self.account.deposit(300.0)
        self.assertEqual(self.account.balance, 300.0)

    def test_deposit_adds_to_existing_balance(self):
        self.account.deposit(100.0)
        self.account.deposit(300.0)
        self.assertEqual(self.account.balance, 400.0)


class TestAccountWithdrawal(unittest.TestCase):
    """Q2(ii) — Withdrawal greater than balance raises InsufficientFundsError."""

    def setUp(self):
        self.account = Account("test_user", initial_balance=100.0)

    def test_overdraft_raises_insufficient_funds(self):
        with self.assertRaises(InsufficientFundsError):
            self.account.withdraw(200.0)

    def test_exact_balance_withdrawal_succeeds(self):
        self.account.withdraw(100.0)
        self.assertEqual(self.account.balance, 0.0)

    def test_balance_unchanged_after_failed_withdrawal(self):
        try:
            self.account.withdraw(500.0)
        except InsufficientFundsError:
            pass
        self.assertEqual(self.account.balance, 100.0)


class TestAccountNegativeDeposit(unittest.TestCase):
    """Q2(iii) — Depositing a negative amount raises InvalidInputError."""

    def setUp(self):
        self.account = Account("test_user", initial_balance=0.0)

    def test_negative_deposit_raises_invalid_input(self):
        with self.assertRaises(InvalidInputError):
            self.account.deposit(-50.0)

    def test_zero_deposit_raises_invalid_input(self):
        with self.assertRaises(InvalidInputError):
            self.account.deposit(0.0)


class TestAccountNegativeInitialBalance(unittest.TestCase):
    """Q2(iv) — Creating an Account with a negative initial balance raises InvalidInputError."""

    def test_negative_initial_balance_raises_invalid_input(self):
        with self.assertRaises(InvalidInputError):
            Account("test_user", initial_balance=-100.0)

    def test_zero_initial_balance_is_allowed(self):
        acc = Account("test_user", initial_balance=0.0)
        self.assertEqual(acc.balance, 0.0)

    def test_positive_initial_balance_is_allowed(self):
        acc = Account("test_user", initial_balance=500.0)
        self.assertEqual(acc.balance, 500.0)


# ─────────────────────────────────────────────────────────────────────────────
# Q3 — Unit Tests for UserAuth
# ─────────────────────────────────────────────────────────────────────────────

class TestUserAuthShortPassword(unittest.TestCase):
    """Q3(i) — Registering with a password shorter than 8 chars raises InvalidInputError."""

    def setUp(self):
        self.auth = UserAuth()

    def test_password_too_short_raises_invalid_input(self):
        with self.assertRaises(InvalidInputError):
            self.auth.register("alice", "abc")

    def test_password_exactly_7_chars_raises_invalid_input(self):
        with self.assertRaises(InvalidInputError):
            self.auth.register("alice", "1234567")

    def test_password_exactly_8_chars_succeeds(self):
        # Should NOT raise
        self.auth.register("alice", "12345678")


class TestUserAuthLogin(unittest.TestCase):
    """Q3(ii) — Logging in with the correct password returns a non-empty token string."""

    def setUp(self):
        self.auth = UserAuth()
        self.auth.register("alice", "securepassword")

    def test_login_returns_non_empty_token(self):
        token = self.auth.login("alice", "securepassword")
        self.assertIsInstance(token, str)
        self.assertGreater(len(token), 0)

    def test_wrong_password_raises_authentication_error(self):
        with self.assertRaises(AuthenticationError):
            self.auth.login("alice", "wrongpassword")


class TestUserAuthLogout(unittest.TestCase):
    """Q3(iii) — After logout, is_authenticated() returns False for the used token."""

    def setUp(self):
        self.auth = UserAuth()
        self.auth.register("alice", "securepassword")

    def test_token_invalid_after_logout(self):
        token = self.auth.login("alice", "securepassword")
        self.assertTrue(self.auth.is_authenticated(token))
        self.auth.logout(token)
        self.assertFalse(self.auth.is_authenticated(token))

    def test_other_sessions_unaffected_by_logout(self):
        token1 = self.auth.login("alice", "securepassword")
        token2 = self.auth.login("alice", "securepassword")
        self.auth.logout(token1)
        self.assertFalse(self.auth.is_authenticated(token1))
        self.assertTrue(self.auth.is_authenticated(token2))


class TestUserAuthDuplicateUsername(unittest.TestCase):
    """Q3(iv) — Registering a duplicate username raises InvalidInputError."""

    def setUp(self):
        self.auth = UserAuth()
        self.auth.register("alice", "securepassword")

    def test_duplicate_username_raises_invalid_input(self):
        with self.assertRaises(InvalidInputError):
            self.auth.register("alice", "anotherpassword123")

    def test_different_username_succeeds(self):
        # Should NOT raise
        self.auth.register("bob", "bobpassword123")


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main(verbosity=2)
