"""
SECTION 5 — Performance Testing
CS 311 Software Quality Assurance and Testing
SimpliBank Project

Q13: Written answer — performance testing definition and three types
Q14: Performance test — 1000 user registrations in < 5 seconds
Q15: Performance test — 500 transfers with balance conservation in < 3 seconds
"""

import time
import unittest

from simplibank import Bank, UserAuth, Account

# ─────────────────────────────────────────────────────────────────────────────
# Q13 ANSWER (written)
# ─────────────────────────────────────────────────────────────────────────────
"""
Q13: What is performance testing? Name and briefly describe three types.

PERFORMANCE TESTING is a category of non-functional testing that evaluates how
a system behaves under a given workload with respect to speed, scalability,
resource consumption, and stability. The goal is to ensure the system meets
defined performance requirements (e.g., response-time SLAs, throughput targets)
before it is exposed to real users.

THREE TYPES:

1. LOAD TESTING
   Definition: Simulates the expected (normal to peak) number of concurrent
               users or requests to verify the system performs within acceptable
               limits under anticipated conditions.
   Example in SimpliBank: Simulate 500 users simultaneously logging in and
               checking their balances; assert all responses complete within
               2 seconds.

2. STRESS TESTING
   Definition: Pushes the system beyond its designed capacity to determine
               its breaking point, how it fails, and whether it recovers
               gracefully afterwards.
   Example in SimpliBank: Gradually increase concurrent transfer operations
               until the system starts rejecting requests or producing errors,
               then verify it stabilises once load drops back to normal.

3. SPIKE TESTING
   Definition: Applies a sudden, dramatic surge of load (a "spike") to the
               system in a very short time window and measures how quickly the
               system absorbs and recovers from that spike.
   Example in SimpliBank: Register 10 000 users in a single burst within
               1 second and confirm the system handles the surge without data
               loss or crash, returning to normal latency within 5 seconds.
"""


# ─────────────────────────────────────────────────────────────────────────────
# Q14 — Registration Performance Test (1 000 users in < 5 seconds)
# ─────────────────────────────────────────────────────────────────────────────

class TestRegistrationPerformance(unittest.TestCase):
    """
    Q14: Performance test for bulk user registration.
      (i)   Register 1 000 users programmatically.
      (ii)  Measure total time taken.
      (iii) Assert all 1 000 registrations complete in under 5 seconds.
      (iv)  Print average time per registration in milliseconds.
    """

    NUM_USERS = 1000
    MAX_TOTAL_SECONDS = 5.0

    def test_register_1000_users_within_5_seconds(self):
        auth = UserAuth()

        # (i) + (ii) Register 1 000 users and time it
        start = time.perf_counter()

        for i in range(self.NUM_USERS):
            username = f"perfuser_{i}"
            password = f"Password{i:04d}!"   # always >= 8 chars
            auth.register(username, password)

        elapsed = time.perf_counter() - start

        # (iv) Print average time per registration
        avg_ms = (elapsed / self.NUM_USERS) * 1000
        print(f"\n[Q14] Registered {self.NUM_USERS} users in {elapsed:.4f}s "
              f"| avg {avg_ms:.4f} ms/user")

        # (iii) Assert total time < 5 seconds
        self.assertLess(
            elapsed,
            self.MAX_TOTAL_SECONDS,
            f"Registration of {self.NUM_USERS} users took {elapsed:.4f}s "
            f"which exceeds the {self.MAX_TOTAL_SECONDS}s limit."
        )

    def test_all_registered_users_can_login(self):
        """Bonus: confirm the 1 000 registered accounts are actually usable."""
        auth = UserAuth()

        for i in range(self.NUM_USERS):
            auth.register(f"perfuser_{i}", f"Password{i:04d}!")

        # Spot-check: log in every 100th user
        for i in range(0, self.NUM_USERS, 100):
            token = auth.login(f"perfuser_{i}", f"Password{i:04d}!")
            self.assertTrue(len(token) > 0,
                msg=f"Login failed for perfuser_{i}")


# ─────────────────────────────────────────────────────────────────────────────
# Q15 — Transfer Performance Test (500 transfers in < 3 seconds)
# ─────────────────────────────────────────────────────────────────────────────

class TestTransferPerformance(unittest.TestCase):
    """
    Q15: Performance test for high-volume transfers.
      (i)   Create two accounts each with initial balance 1 000 000.
      (ii)  Perform 500 transfers of 1.0 between the two accounts.
      (iii) Assert the final total balance across both accounts is 2 000 000.
      (iv)  Assert all 500 transfers complete in under 3 seconds.
    """

    NUM_TRANSFERS = 500
    INITIAL_BALANCE = 1_000_000.0
    TRANSFER_AMOUNT = 1.0
    MAX_TOTAL_SECONDS = 3.0

    def test_500_transfers_within_3_seconds_no_money_lost(self):
        bank = Bank()

        # (i) Register two users with large initial balances
        bank.register_user("sender", "senderpass123", self.INITIAL_BALANCE)
        bank.register_user("receiver", "receiverpass123", self.INITIAL_BALANCE)

        sender_token = bank.login("sender", "senderpass123")
        receiver_token = bank.login("receiver", "receiverpass123")

        # (ii) + (iv) Perform 500 transfers and time them
        start = time.perf_counter()

        for i in range(self.NUM_TRANSFERS):
            # Alternate direction every transfer to avoid draining one side
            if i % 2 == 0:
                bank.transfer(sender_token, "receiver", self.TRANSFER_AMOUNT)
            else:
                bank.transfer(receiver_token, "sender", self.TRANSFER_AMOUNT)

        elapsed = time.perf_counter() - start
        avg_ms = (elapsed / self.NUM_TRANSFERS) * 1000

        print(f"\n[Q15] Completed {self.NUM_TRANSFERS} transfers in {elapsed:.4f}s "
              f"| avg {avg_ms:.4f} ms/transfer")

        # (iii) Assert no money was lost — total must still be 2 000 000
        final_sender = bank.get_balance(sender_token)
        final_receiver = bank.get_balance(receiver_token)
        total = final_sender + final_receiver

        self.assertAlmostEqual(
            total,
            self.INITIAL_BALANCE * 2,
            places=6,
            msg=f"Money was lost! Expected {self.INITIAL_BALANCE * 2}, got {total}"
        )

        # (iv) Assert timing constraint
        self.assertLess(
            elapsed,
            self.MAX_TOTAL_SECONDS,
            f"{self.NUM_TRANSFERS} transfers took {elapsed:.4f}s "
            f"which exceeds the {self.MAX_TOTAL_SECONDS}s limit."
        )

    def test_unidirectional_transfers_balance_consistency(self):
        """Verify 500 one-way transfers still preserve total money."""
        bank = Bank()

        bank.register_user("alice", "alicepass123", self.INITIAL_BALANCE)
        bank.register_user("bob", "bobpass123", self.INITIAL_BALANCE)

        alice_token = bank.login("alice", "alicepass123")
        bob_token = bank.login("bob", "bobpass123")

        # Alice sends 1.0 to bob 500 times
        for _ in range(self.NUM_TRANSFERS):
            bank.transfer(alice_token, "bob", self.TRANSFER_AMOUNT)

        expected_alice = self.INITIAL_BALANCE - (self.NUM_TRANSFERS * self.TRANSFER_AMOUNT)
        expected_bob = self.INITIAL_BALANCE + (self.NUM_TRANSFERS * self.TRANSFER_AMOUNT)

        self.assertAlmostEqual(bank.get_balance(alice_token), expected_alice, places=6)
        self.assertAlmostEqual(bank.get_balance(bob_token), expected_bob, places=6)

        total = bank.get_balance(alice_token) + bank.get_balance(bob_token)
        self.assertAlmostEqual(total, self.INITIAL_BALANCE * 2, places=6)


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    unittest.main(verbosity=2)
