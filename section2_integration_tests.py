"""
SECTION 2 — Integration Testing
CS 311 Software Quality Assurance and Testing
SimpliBank Project

Q4: Written answer (see comments below)
Q5: Integration tests for the Bank class
Q6: Full workflow integration test
"""

import unittest
from simplibank import (
    Bank,
    InsufficientFundsError, InvalidInputError, AuthenticationError
)

# ─────────────────────────────────────────────────────────────────────────────
# Q4 ANSWER (written)
# ─────────────────────────────────────────────────────────────────────────────
"""
Q4: Explain the difference between unit testing and integration testing. Give
    one example from the SimpliBank system where integration testing catches a
    bug that unit testing would miss.

UNIT TESTING tests a single component in complete isolation. Every external
dependency is replaced with a stub or mock so that only the logic of the unit
itself is exercised. The goal is to verify correctness of individual contracts.

INTEGRATION TESTING tests how two or more real components behave when wired
together. No mocking of the components being integrated — the test exercises
the actual interaction paths between them. The goal is to verify that the
interfaces and data flows between components are correct.

Key differences:
  Scope  : Unit → one class/function | Integration → multiple real components
  Goal   : Unit → unit contract       | Integration → inter-component protocol
  Speed  : Unit → very fast           | Integration → slower (more setup)
  Fault  : Unit → pinpoints the unit  | Integration → exposes interaction bugs

SIMPLIBANK EXAMPLE:
  Unit tests for Account verify that deposit() and withdraw() work correctly
  on their own.  Unit tests for UserAuth verify that login() returns a valid
  token and logout() invalidates it.

  But neither unit test suite can catch a bug where the Bank.transfer() method
  calls auth.get_username(token) correctly but then looks up the WRONG account
  key in self._accounts (e.g., due to a key mismatch between the auth system
  and the accounts dictionary). That bug only surfaces when Account and
  UserAuth are integrated inside Bank and exercised together — exactly what
  an integration test does.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Q5 — Integration Tests for Bank
# ─────────────────────────────────────────────────────────────────────────────

class TestBankGetBalance(unittest.TestCase):
    """Q5(i) — After register_user() and login(), get_balance() returns correct initial balance."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123", initial_balance=500.0)
        self.token = self.bank.login("alice", "alicepass123")

    def test_initial_balance_after_login(self):
        self.assertEqual(self.bank.get_balance(self.token), 500.0)

    def test_zero_initial_balance(self):
        self.bank.register_user("bob", "bobpass123", initial_balance=0.0)
        token = self.bank.login("bob", "bobpass123")
        self.assertEqual(self.bank.get_balance(token), 0.0)


class TestBankTransfer(unittest.TestCase):
    """Q5(ii) — transfer() between two users correctly updates both account balances."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123", initial_balance=1000.0)
        self.bank.register_user("bob", "bobpass123", initial_balance=0.0)
        self.alice_token = self.bank.login("alice", "alicepass123")
        self.bob_token = self.bank.login("bob", "bobpass123")

    def test_transfer_updates_both_balances(self):
        self.bank.transfer(self.alice_token, "bob", 300.0)
        self.assertEqual(self.bank.get_balance(self.alice_token), 700.0)
        self.assertEqual(self.bank.get_balance(self.bob_token), 300.0)

    def test_full_balance_transfer(self):
        self.bank.transfer(self.alice_token, "bob", 1000.0)
        self.assertEqual(self.bank.get_balance(self.alice_token), 0.0)
        self.assertEqual(self.bank.get_balance(self.bob_token), 1000.0)


class TestBankTransferInvalidToken(unittest.TestCase):
    """Q5(iii) — transfer() with an invalid (logged-out) token raises AuthenticationError."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123", initial_balance=1000.0)
        self.bank.register_user("bob", "bobpass123", initial_balance=0.0)
        self.alice_token = self.bank.login("alice", "alicepass123")

    def test_logged_out_token_raises_authentication_error(self):
        self.bank.logout(self.alice_token)
        with self.assertRaises(AuthenticationError):
            self.bank.transfer(self.alice_token, "bob", 100.0)

    def test_bogus_token_raises_authentication_error(self):
        with self.assertRaises(AuthenticationError):
            self.bank.transfer("totally_fake_token", "bob", 100.0)


class TestBankTransferInsufficientFunds(unittest.TestCase):
    """Q5(iv) — transfer of more than sender's balance raises InsufficientFundsError."""

    def setUp(self):
        self.bank = Bank()
        self.bank.register_user("alice", "alicepass123", initial_balance=200.0)
        self.bank.register_user("bob", "bobpass123", initial_balance=0.0)
        self.alice_token = self.bank.login("alice", "alicepass123")

    def test_overdraft_transfer_raises_insufficient_funds(self):
        with self.assertRaises(InsufficientFundsError):
            self.bank.transfer(self.alice_token, "bob", 500.0)

    def test_sender_balance_unchanged_after_failed_transfer(self):
        try:
            self.bank.transfer(self.alice_token, "bob", 500.0)
        except InsufficientFundsError:
            pass
        self.assertEqual(self.bank.get_balance(self.alice_token), 200.0)


# ─────────────────────────────────────────────────────────────────────────────
# Q6 — Complete Workflow Integration Test
# ─────────────────────────────────────────────────────────────────────────────

class TestBankCompleteWorkflow(unittest.TestCase):
    """
    Q6: Single integration test simulating the full alice→bob workflow.
    Steps:
      (i)   Register alice and bob.
      (ii)  Login as alice; deposit 1000.0 into her account.
      (iii) Transfer 400.0 from alice to bob.
      (iv)  Assert alice's balance == 600.0 and bob's balance == 400.0.
      (v)   Assert transaction history of both accounts contains correct types.
    """

    def test_full_alice_bob_workflow(self):
        bank = Bank()

        # (i) Register users
        bank.register_user("alice", "alicepass123", initial_balance=0.0)
        bank.register_user("bob", "bobpass123", initial_balance=0.0)

        # (ii) Login as alice and deposit 1000.0
        alice_token = bank.login("alice", "alicepass123")
        bank.deposit(alice_token, 1000.0)
        self.assertEqual(bank.get_balance(alice_token), 1000.0)

        # (iii) Transfer 400.0 from alice to bob
        bank.transfer(alice_token, "bob", 400.0)

        # (iv) Assert final balances
        bob_token = bank.login("bob", "bobpass123")
        self.assertEqual(bank.get_balance(alice_token), 600.0)
        self.assertEqual(bank.get_balance(bob_token), 400.0)

        # (v) Assert transaction history
        alice_history = bank.get_transaction_history(alice_token)
        bob_history = bank.get_transaction_history(bob_token)

        alice_types = [tx["type"] for tx in alice_history]
        bob_types = [tx["type"] for tx in bob_history]

        # Alice: deposit then withdrawal (from transfer)
        self.assertIn("deposit", alice_types)
        self.assertIn("withdrawal", alice_types)

        # Bob: deposit (from transfer received)
        self.assertIn("deposit", bob_types)


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main(verbosity=2)
