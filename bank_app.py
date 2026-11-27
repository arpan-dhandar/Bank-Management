import hashlib
import hmac
import json
import os
import re
import secrets
import string
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import streamlit as st

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
DB_FILE = Path("data.json")
MIN_AGE = 18
MAX_AGE = 120
MAX_DEPOSIT = 100000
MAX_FAILED_ATTEMPTS = 5
LOCKOUT_MINUTES = 5
PBKDF2_ROUNDS = 200_000
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


# ----------------------------------------------------------------------------
# Security helpers
# ----------------------------------------------------------------------------
def hash_pin(pin: str, salt_hex: str) -> str:
    return hashlib.pbkdf2_hmac(
        "sha256", pin.encode(), bytes.fromhex(salt_hex), PBKDF2_ROUNDS
    ).hex()


def new_pin_record(pin: str) -> dict:
    salt = secrets.token_hex(16)
    return {"pin_salt": salt, "pin_hash": hash_pin(pin, salt)}


def verify_pin(pin: str, record: dict) -> bool:
    expected = record.get("pin_hash", "")
    actual = hash_pin(pin, record["pin_salt"])
    return hmac.compare_digest(expected, actual)


def valid_pin(pin: str) -> bool:
    return len(pin) == 4 and pin.isdigit()


# ----------------------------------------------------------------------------
# Storage helpers
# ----------------------------------------------------------------------------
def migrate_record(rec: dict) -> bool:
    """Upgrade records from the old format (plain-text pin). Returns True if changed."""
    changed = False
    if "pin" in rec:
        rec.update(new_pin_record(str(rec.pop("pin"))))
        changed = True
    for key, default in (("transactions", []), ("failed_attempts", 0), ("locked_until", None)):
        if key not in rec:
            rec[key] = default
            changed = True
    return changed


def load_data() -> list:
    if not DB_FILE.exists():
        return []
    try:
        with open(DB_FILE, encoding="utf-8") as fs:
            data = json.load(fs)
    except (json.JSONDecodeError, OSError) as err:
        st.error(f"Could not read {DB_FILE}: {err}")
        st.stop()

    if any([migrate_record(rec) for rec in data]):
        save_data(data)
    return data


def save_data(data: list) -> None:
    """Atomic write so a crash mid-save can never corrupt data.json."""
    fd, tmp_path = tempfile.mkstemp(dir=DB_FILE.parent or ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fs:
            json.dump(data, fs, indent=2)
        os.replace(tmp_path, DB_FILE)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def find_account(data: list, acc_no: str):
    return next((r for r in data if r["accountNo"] == acc_no), None)


def generate_account_no(data: list) -> str:
    existing = {r["accountNo"] for r in data}
    rng = secrets.SystemRandom()
    while True:
        chars = (
            [secrets.choice(string.ascii_letters) for _ in range(3)]
            + [secrets.choice(string.digits) for _ in range(3)]
            + [secrets.choice("!@#$%&*~?")]
        )
        rng.shuffle(chars)
        acc_no = "".join(chars)
        if acc_no not in existing:
            return acc_no


def add_transaction(rec: dict, kind: str, amount: float) -> None:
    rec["transactions"].append(
        {
            "time": datetime.now().isoformat(timespec="seconds"),
            "type": kind,
            "amount": amount,
            "balance_after": rec["balance"],
        }
    )


# ----------------------------------------------------------------------------
# Authentication
# ----------------------------------------------------------------------------
def authenticate(data: list, acc_no: str, pin: str):
    """Returns (record, error_message). Applies lockout after repeated failures."""
    rec = find_account(data, acc_no.strip())
    if rec is None:
        return None, "Invalid account number or PIN."

    locked_until = rec.get("locked_until")
    if locked_until and datetime.fromisoformat(locked_until) > datetime.now():
        return None, f"Account locked due to repeated failures. Try again after {locked_until[11:16]}."

    if verify_pin(pin, rec):
        rec["failed_attempts"] = 0
        rec["locked_until"] = None
        save_data(data)
        return rec, None

    rec["failed_attempts"] += 1
    if rec["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
        rec["locked_until"] = (datetime.now() + timedelta(minutes=LOCKOUT_MINUTES)).isoformat(
            timespec="seconds"
        )
        rec["failed_attempts"] = 0
    save_data(data)
    return None, "Invalid account number or PIN."


# ----------------------------------------------------------------------------
# UI helpers
# ----------------------------------------------------------------------------
def flash(message: str, kind: str = "success") -> None:
    st.session_state["flash"] = (kind, message)


def show_flash() -> None:
    if "flash" in st.session_state:
        kind, message = st.session_state.pop("flash")
        getattr(st, kind)(message)


def logout() -> None:
    st.session_state.pop("acc_no", None)


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def page_create_account(data: list) -> None:
    st.subheader("Create a new account")
    with st.form("create_account", clear_on_submit=False):
        name = st.text_input("Full name")
        age = st.number_input("Age", min_value=1, max_value=MAX_AGE, value=18, step=1)
        email = st.text_input("Email")
        pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        pin2 = st.text_input("Confirm PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create account", type="primary")

    if not submitted:
        return

    errors = []
    if not name.strip():
        errors.append("Name is required.")
    if age < MIN_AGE:
        errors.append(f"You must be at least {MIN_AGE} years old.")
    if not EMAIL_RE.match(email.strip()):
        errors.append("Enter a valid email address.")
    if not valid_pin(pin):
        errors.append("PIN must be exactly 4 digits.")
    elif pin != pin2:
        errors.append("PINs do not match.")

    if errors:
        for e in errors:
            st.error(e)
        return

    acc_no = generate_account_no(data)
    record = {
        "name": name.strip(),
        "age": int(age),
        "email": email.strip(),
        "accountNo": acc_no,
        "balance": 0.0,
        "transactions": [],
        "failed_attempts": 0,
        "locked_until": None,
        **new_pin_record(pin),
    }
    data.append(record)
    save_data(data)

    st.success("Account created successfully!")
    st.write("Please note down your account number (you need it to log in):")
    st.code(acc_no, language=None)


def page_login(data: list) -> None:
    st.subheader("Log in")
    with st.form("login"):
        acc_no = st.text_input("Account number")
        pin = st.text_input("PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Log in", type="primary")

    if submitted:
        rec, error = authenticate(data, acc_no, pin)
        if error:
            st.error(error)
        else:
            st.session_state["acc_no"] = rec["accountNo"]
            st.rerun()


def tab_details(rec: dict) -> None:
    st.metric("Current balance", f"₹ {rec['balance']:,.2f}")
    st.write(f"**Name:** {rec['name']}")
    st.write(f"**Age:** {rec['age']}")
    st.write(f"**Email:** {rec['email']}")
    st.write("**Account number:**")
    st.code(rec["accountNo"], language=None)


def tab_deposit(data: list, rec: dict) -> None:
    with st.form("deposit", clear_on_submit=True):
        amount = st.number_input(
            f"Amount to deposit (max ₹{MAX_DEPOSIT:,} per transaction)",
            min_value=0.0, max_value=float(MAX_DEPOSIT), step=100.0, format="%.2f",
        )
        submitted = st.form_submit_button("Deposit", type="primary")

    if submitted:
        if amount <= 0:
            st.error("Enter an amount greater than zero.")
            return
        rec["balance"] = round(rec["balance"] + amount, 2)
        add_transaction(rec, "Deposit", amount)
        save_data(data)
        flash(f"₹{amount:,.2f} deposited successfully.")
        st.rerun()


def tab_withdraw(data: list, rec: dict) -> None:
    with st.form("withdraw", clear_on_submit=True):
        amount = st.number_input(
            "Amount to withdraw", min_value=0.0, step=100.0, format="%.2f"
        )
        submitted = st.form_submit_button("Withdraw", type="primary")

    if submitted:
        if amount <= 0:
            st.error("Enter an amount greater than zero.")
        elif amount > rec["balance"]:
            st.error("Insufficient balance.")
        else:
            rec["balance"] = round(rec["balance"] - amount, 2)
            add_transaction(rec, "Withdrawal", amount)
            save_data(data)
            flash(f"₹{amount:,.2f} withdrawn successfully.")
            st.rerun()


def tab_update(data: list, rec: dict) -> None:
    st.caption("Age, account number and balance cannot be changed. Leave a field empty to keep it.")
    with st.form("update_details"):
        name = st.text_input("New name", placeholder=rec["name"])
        email = st.text_input("New email", placeholder=rec["email"])
        new_pin = st.text_input("New PIN (4 digits)", type="password", max_chars=4)
        current_pin = st.text_input("Current PIN (required to save changes)", type="password", max_chars=4)
        submitted = st.form_submit_button("Update details", type="primary")

    if not submitted:
        return

    if not current_pin or not verify_pin(current_pin, rec):
        st.error("Current PIN is incorrect.")
        return
    if email.strip() and not EMAIL_RE.match(email.strip()):
        st.error("Enter a valid email address.")
        return
    if new_pin and not valid_pin(new_pin):
        st.error("New PIN must be exactly 4 digits.")
        return
    if not (name.strip() or email.strip() or new_pin):
        st.info("Nothing to update.")
        return

    if name.strip():
        rec["name"] = name.strip()
    if email.strip():
        rec["email"] = email.strip()
    if new_pin:
        rec.update(new_pin_record(new_pin))
    save_data(data)
    flash("Details updated successfully.")
    st.rerun()


def tab_history(rec: dict) -> None:
    if not rec["transactions"]:
        st.info("No transactions yet.")
        return
    rows = [
        {
            "Time": t["time"].replace("T", " "),
            "Type": t["type"],
            "Amount (₹)": t["amount"],
            "Balance after (₹)": t["balance_after"],
        }
        for t in reversed(rec["transactions"])
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)


def tab_delete(data: list, rec: dict) -> None:
    st.warning("Deleting your account is permanent and cannot be undone.")
    with st.form("delete_account"):
        pin = st.text_input("Enter your PIN to confirm", type="password", max_chars=4)
        confirm = st.checkbox("I understand and want to delete my account")
        submitted = st.form_submit_button("Delete account")

    if not submitted:
        return
    if not confirm:
        st.error("Tick the confirmation box first.")
    elif not verify_pin(pin, rec):
        st.error("Incorrect PIN.")
    else:
        data.remove(rec)
        save_data(data)
        logout()
        flash("Account deleted successfully.")
        st.rerun()


def page_dashboard(data: list, rec: dict) -> None:
    st.subheader(f"Welcome, {rec['name']}")
    tabs = st.tabs(["Details", "Deposit", "Withdraw", "Update", "History", "Delete"])
    with tabs[0]:
        tab_details(rec)
    with tabs[1]:
        tab_deposit(data, rec)
    with tabs[2]:
        tab_withdraw(data, rec)
    with tabs[3]:
        tab_update(data, rec)
    with tabs[4]:
        tab_history(rec)
    with tabs[5]:
        tab_delete(data, rec)


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="Bank Management System", page_icon="🏦")
    st.title("🏦 Bank Management System")
    show_flash()

    data = load_data()
    acc_no = st.session_state.get("acc_no")

    if acc_no:
        rec = find_account(data, acc_no)
        if rec is None:
            logout()
            st.rerun()
        with st.sidebar:
            st.write(f"Logged in as **{rec['name']}**")
            if st.button("Log out"):
                logout()
                st.rerun()
        page_dashboard(data, rec)
    else:
        login_tab, create_tab = st.tabs(["Log in", "Create account"])
        with login_tab:
            page_login(data)
        with create_tab:
            page_create_account(data)


if __name__ == "__main__":
    main()