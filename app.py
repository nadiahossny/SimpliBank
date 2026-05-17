"""
SimpliBank — Flask Web Server
app.py
"""

import secrets
from flask import Flask, request, jsonify, render_template, session

from simplibank import (
    Bank,
    InsufficientFundsError,
    InvalidInputError,
    AuthenticationError,
    AccountLockedError,
)

app = Flask(__name__)
app.secret_key = secrets.token_hex(32)

bank = Bank()

try:
    bank.register_user("demo",  "demo1234",  initial_balance=1000.0)
    bank.register_user("alice", "alice1234", initial_balance=500.0)
except InvalidInputError:
    pass


def ok(data: dict = None):
    return jsonify({"ok": True, **(data or {})})

def err(message: str, status: int = 400):
    return jsonify({"ok": False, "error": message}), status

def current_token():
    return session.get("token")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/register", methods=["POST"])
def api_register():
    data     = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    balance  = float(data.get("initial_balance") or 0)
    try:
        bank.register_user(username, password, initial_balance=balance)
        return ok({"message": f"Account '{username}' created."})
    except InvalidInputError as e:
        return err(str(e))
    except ValueError:
        return err("Invalid balance amount.")


@app.route("/api/login", methods=["POST"])
def api_login():
    data     = request.get_json()
    username = (data.get("username") or "").strip()
    password = data.get("password") or ""
    try:
        token = bank.login(username, password)
        session["token"]    = token
        session["username"] = username
        return ok({"username": username})
    except AccountLockedError as e:
        return err(str(e), 403)
    except AuthenticationError as e:
        return err(str(e), 401)


@app.route("/api/logout", methods=["POST"])
def api_logout():
    token = current_token()
    if token:
        bank.logout(token)
    session.clear()
    return ok()


@app.route("/api/me")
def api_me():
    token    = current_token()
    username = session.get("username")
    if not token or not bank.get_auth().is_authenticated(token):
        return err("Not authenticated.", 401)
    return ok({"username": username})


@app.route("/api/balance")
def api_balance():
    try:
        balance = bank.get_balance(current_token())
        return ok({"balance": balance})
    except AuthenticationError as e:
        return err(str(e), 401)


@app.route("/api/deposit", methods=["POST"])
def api_deposit():
    data   = request.get_json()
    amount = float(data.get("amount") or 0)
    try:
        bank.deposit(current_token(), amount)
        return ok({"balance": bank.get_balance(current_token())})
    except AuthenticationError as e:
        return err(str(e), 401)
    except (InvalidInputError, ValueError) as e:
        return err(str(e))


@app.route("/api/withdraw", methods=["POST"])
def api_withdraw():
    data   = request.get_json()
    amount = float(data.get("amount") or 0)
    try:
        bank.withdraw(current_token(), amount)
        return ok({"balance": bank.get_balance(current_token())})
    except AuthenticationError as e:
        return err(str(e), 401)
    except (InsufficientFundsError, InvalidInputError, ValueError) as e:
        return err(str(e))


@app.route("/api/transfer", methods=["POST"])
def api_transfer():
    data      = request.get_json()
    recipient = (data.get("recipient") or "").strip()
    amount    = float(data.get("amount") or 0)

    FEE_RATE    = 0.001   # 0.1%
    FEE_MINIMUM = 0.01    # $0.01 floor
    fee   = max(FEE_MINIMUM, round(amount * FEE_RATE, 2))
    total = round(amount + fee, 2)

    try:
        token = current_token()

        # Verify recipient exists before doing anything
        if recipient not in bank._accounts:
            return err(f"Recipient '{recipient}' not found.")

        # Withdraw the full total (amount + fee) from sender in ONE transaction
        bank.withdraw(token, total)

        # Deposit only the amount to the recipient directly on their account
        bank._accounts[recipient].deposit(amount)

        new_balance = bank.get_balance(token)
        return ok({
            "balance": new_balance,
            "amount":  amount,
            "fee":     fee,
            "total":   total,
        })
    except AuthenticationError as e:
        return err(str(e), 401)
    except (InsufficientFundsError, InvalidInputError, ValueError) as e:
        return err(str(e))


@app.route("/api/history")
def api_history():
    try:
        history = bank.get_transaction_history(current_token())
        return ok({"history": history})
    except AuthenticationError as e:
        return err(str(e), 401)


@app.route("/api/users")
def api_users():
    token = current_token()
    try:
        bank.get_balance(token)
    except AuthenticationError as e:
        return err(str(e), 401)

    current_username = session.get("username")
    auth = bank.get_auth()

    users = [
        {
            "username": u,
            "locked":   u in auth._locked,
        }
        for u in bank._accounts
        if u != current_username
    ]
    return ok({"users": users})


if __name__ == "__main__":
    print("\n  ✦ SimpliBank is running!")
    print("  ✦ Open your browser at:  http://localhost:5000")
    print("  ✦ Demo accounts:")
    print("      username: demo    password: demo1234")
    print("      username: alice   password: alice1234\n")
    app.run(debug=True)