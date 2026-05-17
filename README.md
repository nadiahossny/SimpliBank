# SimpliBank — Software Quality Assurance & Testing Project

**Course:** CS 311 — Software Quality Assurance and Testing  
**Semester:** Spring 2025-2026  
**Lecturer:** Dr. Mohamed Mostafa  
**Project:** SimpliBank Online Banking System — Full Testing Suite

---

## Project Overview

SimpliBank is a fictional online banking system used as the subject of a comprehensive software testing project. The system exposes core banking features — registration, login, deposit, withdrawal, and transfer — and is tested across five professional testing disciplines.

---

## Repository Structure

```
project/
│
├── simplibank.py                  # Core banking logic (Account, UserAuth, Bank)
├── app.py                         # Flask REST API web server
├── templates/
│   └── index.html                 # Single-page frontend
├── static/
│   ├── style.css                  # UI stylesheet
│   └── app.js                     # Frontend JavaScript (API calls only)
│
├── section1_unit_tests.py         # Unit tests (Q1–Q3)
├── section2_integration_tests.py  # Integration tests (Q4–Q6)
├── section3_system_tests.py       # System tests (Q7–Q9)
├── section4_security_tests.py     # Security tests (Q10–Q12)
└── section5_performance_tests.py  # Performance tests (Q13–Q15)
```

---

## System Components

| Component  | File             | Responsibility                                                        |
|------------|------------------|-----------------------------------------------------------------------|
| `Account`  | `simplibank.py`  | Manages deposit, withdrawal, balance, and transaction history         |
| `UserAuth` | `simplibank.py`  | Handles registration, SHA-256 hashed login, session tokens, lockout   |
| `Bank`     | `simplibank.py`  | Top-level system combining Account + UserAuth; supports transfers     |
| Flask API  | `app.py`         | REST endpoints serving the frontend; applies a 0.1% transfer fee      |
| Frontend   | `index.html` / `app.py` / `style.css` | Single-page UI — zero banking logic, all calls go to Flask |

---

## How to Run

### Prerequisites

```bash
pip install flask
```

### Start the server

```bash
python app.py
```

Then open **http://localhost:5000** in your browser.

**Demo accounts pre-loaded at startup:**

| Username | Password   | Balance |
|----------|------------|---------|
| demo     | demo1234   | $1000   |
| alice    | alice1234  | $500    |

---

## How to Run the Tests

Each section is an independent Python file using the `unittest` framework.

```bash
# Section 1 — Unit Tests
python -m pytest section1_unit_tests.py -v

# Section 2 — Integration Tests
python -m pytest section2_integration_tests.py -v

# Section 3 — System Tests
python -m pytest section3_system_tests.py -v

# Section 4 — Security Tests
python -m pytest section4_security_tests.py -v

# Section 5 — Performance Tests
python -m pytest section5_performance_tests.py -v

# Run ALL sections at once
python -m pytest section*.py -v
```

---

## Section 1 — Unit Testing

**Purpose:** Verify the smallest individual units (classes/methods) in complete isolation.

### Q1 — Written Answer

Unit testing confirms that each function or class behaves exactly as specified, independently of all other components. Isolation guarantees that a failing test points directly at the unit under test — no other component can be blamed. In SimpliBank, a failing `Account.deposit()` unit test proves the bug is in `Account`, not in `UserAuth` or `Bank`.

### Q2 — Account Unit Tests

| Test Class                        | What it checks                                                    |
|-----------------------------------|-------------------------------------------------------------------|
| `TestAccountDeposit`              | A deposit of 300.0 increases balance; multiple deposits accumulate |
| `TestAccountWithdrawal`           | Overdraft raises `InsufficientFundsError`; balance unchanged on fail |
| `TestAccountNegativeDeposit`      | Depositing 0 or negative raises `InvalidInputError`               |
| `TestAccountNegativeInitialBalance` | Negative initial balance raises `InvalidInputError`             |

### Q3 — UserAuth Unit Tests

| Test Class                        | What it checks                                                    |
|-----------------------------------|-------------------------------------------------------------------|
| `TestUserAuthShortPassword`       | Password < 8 chars raises `InvalidInputError`; exactly 8 is OK   |
| `TestUserAuthLogin`               | Correct password returns a non-empty token; wrong password fails  |
| `TestUserAuthLogout`              | Token is invalid after logout; other sessions unaffected          |
| `TestUserAuthDuplicateUsername`   | Duplicate username raises `InvalidInputError`                     |

---

## Section 2 — Integration Testing

**Purpose:** Verify that two or more real components interact correctly when wired together.

### Q4 — Written Answer (Unit vs Integration)

Unit tests verify a single component in isolation. Integration tests wire real components together and verify their interfaces. A bug in `Bank.transfer()` that looks up the wrong account key can never be caught by unit tests alone — only integration testing exposes it because it requires `Account` and `UserAuth` to work together inside `Bank`.

### Q5 — Bank Integration Tests

| Test Class                         | What it checks                                                   |
|------------------------------------|------------------------------------------------------------------|
| `TestBankGetBalance`               | After `register_user()` + `login()`, balance equals initial value |
| `TestBankTransfer`                 | Transfer deducts from sender and credits receiver correctly       |
| `TestBankTransferInvalidToken`     | Logged-out / fake token raises `AuthenticationError`             |
| `TestBankTransferInsufficientFunds`| Overdraft transfer raises `InsufficientFundsError`; balance unchanged |

### Q6 — Complete Workflow Integration Test

`TestBankCompleteWorkflow.test_full_alice_bob_workflow` walks through:

1. Register alice and bob
2. Login as alice → deposit 1000.0 → assert balance == 1000.0
3. Transfer 400.0 from alice to bob
4. Assert alice == 600.0, bob == 400.0
5. Assert alice's history contains both `deposit` and `withdrawal`; bob's contains `deposit`

---

## Section 3 — System Testing

**Purpose:** Validate complete end-to-end user journeys against the full deployed system (black-box, user-perspective).

### Q7 — Written Answer (System vs Integration)

Integration testing checks that specific pairs of components work together. System testing validates the *entire* application — all components, realistic environment, purely from the user's perspective. Example: integration tests confirm `Bank.transfer()` moves money; a system test registers two users, deposits, transfers, verifies balances, logs out, and asserts tokens are dead.

### Q8 — Full User Journey Test (`TestFullUserJourney`)

1. user1 and user2 register with 0 balance
2. user1 deposits 800.0; user2 deposits 200.0
3. user1 transfers 300.0 to user2
4. Verify: user1 == 500.0, user2 == 500.0
5. Both logout; tokens must be invalid; any operation raises `AuthenticationError`

### Q9 — Sequential Chain Transfer Test (`TestSequentialChainTransfers`)

Three users A (500), B (500), C (500):

- A → B: 200 → A=300, B=700, C=500
- B → C: 300 → A=300, B=400, C=800
- Conservation check: total must still equal **1500.0**
- Transaction histories verified for all participants

---

## Section 4 — Security Validation Testing

**Purpose:** Ensure the system protects against unauthorized access, misuse, and common attack vectors.

### Q10 — Three Security Vulnerabilities

| Vulnerability                          | How to test it                                                                 |
|----------------------------------------|--------------------------------------------------------------------------------|
| **Weak / plaintext password storage**  | Retrieve the stored hash; assert it ≠ plaintext; assert length == 64 (SHA-256) |
| **Brute-force / credential stuffing**  | Make 5 failed logins; assert even the correct password is then rejected        |
| **Session token hijacking after logout** | Log in → record token → logout → attempt operation → assert `AuthenticationError` |

### Q11 — Security Tests

| Test Class                          | What it checks                                                    |
|-------------------------------------|-------------------------------------------------------------------|
| `TestGetBalanceWithoutToken`        | Fake/empty/None token raises `AuthenticationError`                |
| `TestBruteForceAccountLockout`      | Account locked after 5 failures; 4 failures still allow correct login |
| `TestLoggedOutTokenCannotTransfer`  | Logged-out token cannot transfer; alice's balance stays intact    |
| `TestPasswordHashedStorage`         | Stored hash ≠ plaintext; length == 64; different passwords → different hashes |

### Q12 — Security Flaw and Fix

**Flaw:** `self._users[username] == password` compares the stored hash directly against the plaintext password. This either stores passwords in plaintext (catastrophic breach risk) or makes login impossible if they are properly hashed.

**Fix (`FixedUserAuth.login`):**

```python
if self._users[username] != self._hash(password):   # hash the input first
    self._failed_attempts[username] += 1
    if self._failed_attempts[username] >= self.MAX_FAILED_ATTEMPTS:
        self._locked.add(username)
        raise AccountLockedError(...)
    raise AuthenticationError("Invalid credentials.")
```

Key changes: hash the supplied password before comparison, and add lockout logic.

---

## Section 5 — Performance Testing

**Purpose:** Verify the system meets speed, scalability, and data-integrity requirements under load.

### Q13 — Performance Testing Types

| Type             | Description                                                                              |
|------------------|------------------------------------------------------------------------------------------|
| **Load Testing** | Simulates expected concurrent usage; verifies SLAs are met under normal-to-peak load     |
| **Stress Testing**| Pushes beyond designed capacity to find the breaking point and verify graceful recovery  |
| **Spike Testing** | Applies a sudden, dramatic surge of load in a very short window to test burst resilience |

### Q14 — Registration Performance Test

- Registers **1,000 users** programmatically
- Asserts completion in **< 5 seconds**
- Prints average time per registration in milliseconds
- Bonus: spot-checks every 100th user can actually log in

### Q15 — Transfer Performance Test

- Two accounts, each with initial balance **$1,000,000**
- **500 alternating transfers** of $1.00
- Asserts total across both accounts still equals **$2,000,000** (no money lost)
- Asserts all 500 transfers complete in **< 3 seconds**

---

## Requirements Checklist

| Section | Question | Status |
|---------|----------|--------|
| 1 — Unit | Q1 Written answer | ✅ |
| 1 — Unit | Q2 Account tests (4 cases) | ✅ |
| 1 — Unit | Q3 UserAuth tests (4 cases) | ✅ |
| 2 — Integration | Q4 Written answer | ✅ |
| 2 — Integration | Q5 Bank tests (4 cases) | ✅ |
| 2 — Integration | Q6 Complete workflow test | ✅ |
| 3 — System | Q7 Written answer | ✅ |
| 3 — System | Q8 Full user journey test | ✅ |
| 3 — System | Q9 Chain transfer test | ✅ |
| 4 — Security | Q10 Written answer (3 vulnerabilities) | ✅ |
| 4 — Security | Q11 Security tests (4 cases) | ✅ |
| 4 — Security | Q12 Flaw identification + fixed code | ✅ |
| 5 — Performance | Q13 Written answer (3 types) | ✅ |
| 5 — Performance | Q14 1000-user registration test | ✅ |
| 5 — Performance | Q15 500-transfer performance test | ✅ |

**All 15 questions answered. All 20 marks covered.**

---

## Key Design Decisions

### Why is `Bank.transfer()` tested in integration tests, not unit tests?

`Bank.transfer()` depends on both `UserAuth` (for token validation) and `Account` (for the actual debit/credit). Unit testing either one alone cannot verify the end-to-end data flow. Only an integration test wiring all three classes together can catch bugs like a key mismatch between the auth system and the accounts dictionary.

### Why does the Flask transfer endpoint use direct account access?

The `/api/transfer` route in `app.py` applies a **0.1% fee** (minimum $0.01). It withdraws `amount + fee` from the sender using `Bank.withdraw()` (authenticated), then deposits only `amount` to the recipient directly via `bank._accounts[recipient].deposit()`. This ensures the fee is collected correctly while keeping the deposit atomic.

### Why are passwords stored as SHA-256 hashes?

`UserAuth._hash()` produces a 64-character hexadecimal SHA-256 digest. The plaintext password is never stored. This means that even if an attacker dumps the `_users` dictionary, they cannot recover the original passwords without a preimage attack.

---