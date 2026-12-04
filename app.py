import json
import random
import string
from pathlib import Path

import streamlit as st

DB_FILE = Path("data.json")
MAX_DEPOSIT = 10000

st.set_page_config(page_title="Simple Bank", page_icon="🏦", layout="centered")


# ---------- Storage (same data.json format as the original script) ----------
def load_data():
    try:
        return json.loads(DB_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_data(data):
    DB_FILE.write_text(json.dumps(data, indent=2))


def generate_account(existing):
    taken = {u["accountNo"] for u in existing}
    while True:
        chars = (
            random.choices(string.digits, k=3)
            + random.choices(string.ascii_letters, k=2)
            + random.choices("!@#$%^&*()_", k=1)
        )
        random.shuffle(chars)
        acc = "".join(chars)
        if acc not in taken:
            return acc


def find_user(data, account_no, pin=None):
    for u in data:
        if u["accountNo"] == account_no and (pin is None or str(u["pin"]) == str(pin)):
            return u
    return None


# ---------- Session ----------
if "account_no" not in st.session_state:
    st.session_state.account_no = None


def logout():
    st.session_state.account_no = None


# ---------- Pages ----------
def page_create_account():
    st.subheader("Open a new account")
    with st.form("create_account", clear_on_submit=False):
        name = st.text_input("Full name")
        col1, col2 = st.columns(2)
        age = col1.number_input("Age", min_value=1, max_value=120, value=18, step=1)
        phone = col2.text_input("Contact number")
        email = st.text_input("Email")
        pin = st.text_input("Choose a 4-digit PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Create account", use_container_width=True)

    if not submitted:
        return

    errors = []
    if not name.strip():
        errors.append("Name is required.")
    if age < 18:
        errors.append("You must be at least 18 years old.")
    if not phone.isdigit():
        errors.append("Contact number must contain digits only.")
    if "@" not in email or "." not in email:
        errors.append("Please enter a valid email.")
    if not (pin.isdigit() and len(pin) == 4):
        errors.append("PIN must be exactly 4 digits.")

    if errors:
        for e in errors:
            st.error(e)
        return

    data = load_data()
    info = {
        "name": name.strip(),
        "age": int(age),
        "Phone": int(phone),
        "email": email.strip(),
        "pin": int(pin),
        "accountNo": generate_account(data),
        "balance": 0,
    }
    data.append(info)
    save_data(data)

    st.success("Account created successfully! 🎉")
    st.info(f"Your account number is  **{info['accountNo']}**  — save it, you need it to log in.")
    st.balloons()


def page_login():
    st.subheader("Log in")
    with st.form("login"):
        account_no = st.text_input("Account number")
        pin = st.text_input("PIN", type="password", max_chars=4)
        submitted = st.form_submit_button("Log in", use_container_width=True)

    if submitted:
        if find_user(load_data(), account_no.strip(), pin):
            st.session_state.account_no = account_no.strip()
            st.rerun()
        else:
            st.error("Invalid account number or PIN.")


def tab_deposit(user, data):
    st.write(f"Maximum per deposit: ₹{MAX_DEPOSIT:,}")
    with st.form("deposit", clear_on_submit=True):
        amount = st.number_input("Amount to deposit (₹)", min_value=0, max_value=MAX_DEPOSIT, step=100)
        if st.form_submit_button("Deposit", use_container_width=True):
            if amount <= 0:
                st.error("Enter an amount greater than 0.")
            else:
                user["balance"] += int(amount)
                save_data(data)
                st.success(f"₹{int(amount):,} deposited successfully.")
                st.rerun()


def tab_withdraw(user, data):
    with st.form("withdraw", clear_on_submit=True):
        amount = st.number_input("Amount to withdraw (₹)", min_value=0, step=100)
        if st.form_submit_button("Withdraw", use_container_width=True):
            if amount <= 0:
                st.error("Enter an amount greater than 0.")
            elif amount > user["balance"]:
                st.error("Insufficient funds.")
            else:
                user["balance"] -= int(amount)
                save_data(data)
                st.success(f"₹{int(amount):,} withdrawn successfully.")
                st.rerun()


def tab_details(user):
    st.write(f"**Name:** {user['name']}")
    st.write(f"**Account number:** `{user['accountNo']}`")
    st.write(f"**Age:** {user['age']}")
    st.write(f"**Phone:** {user['Phone']}")
    st.write(f"**Email:** {user['email']}")


def tab_update(user, data):
    st.caption("Account number and balance can't be changed. Leave PIN blank to keep it.")
    with st.form("update"):
        name = st.text_input("Name", value=user["name"])
        col1, col2 = st.columns(2)
        age = col1.number_input("Age", min_value=18, max_value=120, value=max(int(user["age"]), 18))
        phone = col2.text_input("Contact number", value=str(user["Phone"]))
        email = st.text_input("Email", value=user["email"])
        new_pin = st.text_input("New PIN (optional)", type="password", max_chars=4)
        submitted = st.form_submit_button("Save changes", use_container_width=True)

    if not submitted:
        return

    if not name.strip() or not phone.isdigit() or "@" not in email:
        st.error("Please check name, phone (digits only) and email.")
        return
    if new_pin and not (new_pin.isdigit() and len(new_pin) == 4):
        st.error("PIN must be exactly 4 digits.")
        return

    user.update(name=name.strip(), age=int(age), Phone=int(phone), email=email.strip())
    if new_pin:
        user["pin"] = int(new_pin)
    save_data(data)
    st.success("Details updated successfully.")


def tab_delete(user, data):
    st.warning("This permanently deletes your account and cannot be undone.")
    confirm = st.checkbox("Yes, I really want to delete my account")
    if st.button("Delete my account", type="primary", disabled=not confirm):
        data.remove(user)
        save_data(data)
        logout()
        st.rerun()


def page_dashboard(user, data):
    st.subheader(f"Welcome, {user['name']} 👋")
    st.metric("Current balance", f"₹{user['balance']:,}")

    tabs = st.tabs(["💰 Deposit", "🏧 Withdraw", "📄 Details", "✏️ Update", "🗑️ Delete"])
    with tabs[0]:
        tab_deposit(user, data)
    with tabs[1]:
        tab_withdraw(user, data)
    with tabs[2]:
        tab_details(user)
    with tabs[3]:
        tab_update(user, data)
    with tabs[4]:
        tab_delete(user, data)


# ---------- Main ----------
st.title("🏦 Simple Bank")
st.caption("A demo banking app. Please don't enter real personal or financial information.")

data = load_data()
current = find_user(data, st.session_state.account_no) if st.session_state.account_no else None

if current:
    st.sidebar.write(f"Logged in as **{current['name']}**")
    st.sidebar.button("Log out", on_click=logout, use_container_width=True)
    page_dashboard(current, data)
else:
    st.session_state.account_no = None
    login_tab, create_tab = st.tabs(["Log in", "Create account"])
    with login_tab:
        page_login()
    with create_tab:
        page_create_account()
