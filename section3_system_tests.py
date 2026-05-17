"""
SECTION 3 — System Testing
CS 311 Software Quality Assurance and Testing
SimpliBank Project

Q7: Written answer (see comments below)
Q8: Full user journey system test
Q9: Sequential chain transfer system test
"""

import unittest
from simplibank import Bank, AuthenticationError

# ─────────────────────────────────────────────────────────────────────────────
# Q7 ANSWER (written)
# ─────────────────────────────────────────────────────────────────────────────
"""
Q7: Define system testing. How does it differ from integration testing in its
    scope and goal?

SYSTEM TESTING validates the complete, fully integrated application as a whole
against its specified requirements. The tester interacts with the system
exactly as an end user would — through its public interface — without any
knowledge of, or access to, internal implementation details (black-box
approach). The environment is as close to production as possible.

INTEGRATION TESTING verifies that specific groups of components interact
correctly with each other. It focuses on the interfaces and data contracts
between individual modules (e.g., Bank ↔ Account ↔ UserAuth) and may test
subsystems before the full product is assembled.

Key differences:

  Scope:
    Integration → subset of components wired together (e.g., Bank + UserAuth)
    System      → entire application, all components, realistic environment

  Goal:
    Integration → confirm inter-component interfaces work correctly
    System      → confirm the whole system fulfils end-to-end user requirements

  Perspective:
    Integration → developer/QA — may have partial white-box knowledge
    System      → user-perspective, purely black-box

  Environment:
    Integration → test harness, may stub external services
    System      → full deployment stack, real dependencies

  SimpliBank example:
    An integration test checks that Bank.transfer() deducts from one Account
    and credits another.  A system test goes further: it registers two users,
    performs deposits, transfers, checks balances, logs out, and confirms tokens
    are invalidated — the complete journey a real customer would experience.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Q8 — Full User Journey System Test
# ─────────────────────────────────────────────────────────────────────────────

class TestFullUserJourney(unittest.TestCase):
    """
    Q8: System test for the complete two-user journey.
    Steps:
      (i)   user1 and user2 register; each starts with 0 balance.
      (ii)  user1 deposits 800.0; user2 deposits 200.0.
      (iii) user1 transfers 300.0 to user2.
      (iv)  Verify balances: user1 = 500.0, user2 = 500.0.
      (v)   Both users logout; verify their tokens are no longer valid.
    """

    def test_two_user_full_journey(self):
        bank = Bank()

        # (i) Register both users — initial balance should be 0
        bank.register_user("user1", "user1pass123", initial_balance=0.0)
        bank.register_user("user2", "user2pass123", initial_balance=0.0)

        token1 = bank.login("user1", "user1pass123")
        token2 = bank.login("user2", "user2pass123")

        self.assertEqual(bank.get_balance(token1), 0.0)
        self.assertEqual(bank.get_balance(token2), 0.0)

        # (ii) Deposits
        bank.deposit(token1, 800.0)
        bank.deposit(token2, 200.0)

        self.assertEqual(bank.get_balance(token1), 800.0)
        self.assertEqual(bank.get_balance(token2), 200.0)

        # (iii) Transfer 300.0 from user1 to user2
        bank.transfer(token1, "user2", 300.0)

        # (iv) Verify final balances
        self.assertEqual(bank.get_balance(token1), 500.0)
        self.assertEqual(bank.get_balance(token2), 500.0)

        # (v) Both users logout; tokens must be invalidated
        bank.logout(token1)
        bank.logout(token2)

        self.assertFalse(bank.get_auth().is_authenticated(token1))
        self.assertFalse(bank.get_auth().is_authenticated(token2))

        # Confirm that using an invalidated token raises AuthenticationError
        with self.assertRaises(AuthenticationError):
            bank.get_balance(token1)
        with self.assertRaises(AuthenticationError):
            bank.get_balance(token2)


# ─────────────────────────────────────────────────────────────────────────────
# Q9 — Sequential Chain Transfer System Test
# ─────────────────────────────────────────────────────────────────────────────

class TestSequentialChainTransfers(unittest.TestCase):
    """
    Q9: System test verifying sequential transfers across a chain A → B → C.

    Setup:
      A starts with 500.0, B starts with 500.0, C starts with 500.0.

    Chain:
      A transfers 200.0 to B   → A=300, B=700, C=500
      B transfers 300.0 to C   → A=300, B=400, C=800

    All final balances are verified; total money in system must be preserved.
    """

    def test_sequential_chain_transfers(self):
        bank = Bank()

        # Register three users with equal starting balances
        bank.register_user("userA", "passA12345", initial_balance=500.0)
        bank.register_user("userB", "passB12345", initial_balance=500.0)
        bank.register_user("userC", "passC12345", initial_balance=500.0)

        token_a = bank.login("userA", "passA12345")
        token_b = bank.login("userB", "passB12345")
        token_c = bank.login("userC", "passC12345")

        # Verify starting balances
        self.assertEqual(bank.get_balance(token_a), 500.0)
        self.assertEqual(bank.get_balance(token_b), 500.0)
        self.assertEqual(bank.get_balance(token_c), 500.0)

        # Step 1: A → B (200.0)
        bank.transfer(token_a, "userB", 200.0)
        self.assertEqual(bank.get_balance(token_a), 300.0)
        self.assertEqual(bank.get_balance(token_b), 700.0)
        self.assertEqual(bank.get_balance(token_c), 500.0)  # unchanged

        # Step 2: B → C (300.0)
        bank.transfer(token_b, "userC", 300.0)
        self.assertEqual(bank.get_balance(token_a), 300.0)  # unchanged
        self.assertEqual(bank.get_balance(token_b), 400.0)
        self.assertEqual(bank.get_balance(token_c), 800.0)

        # Conservation check: total money must equal 1500.0
        total = (
            bank.get_balance(token_a) +
            bank.get_balance(token_b) +
            bank.get_balance(token_c)
        )
        self.assertAlmostEqual(total, 1500.0, places=6,
            msg="Total money in the system must be conserved after chain transfers.")

        # Verify transaction histories reflect the chain
        history_a = bank.get_transaction_history(token_a)
        history_b = bank.get_transaction_history(token_b)
        history_c = bank.get_transaction_history(token_c)

        a_types = [tx["type"] for tx in history_a]
        b_types = [tx["type"] for tx in history_b]
        c_types = [tx["type"] for tx in history_c]

        self.assertIn("withdrawal", a_types)      # A sent money
        self.assertIn("deposit", b_types)         # B received from A
        self.assertIn("withdrawal", b_types)      # B sent to C
        self.assertIn("deposit", c_types)         # C received from B


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main(verbosity=2)
