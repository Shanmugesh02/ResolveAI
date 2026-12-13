
import os
import csv
import uuid
import re

from datetime import datetime
from threading import Lock
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)


# ================= FILE CONFIGURATION =================

BASE_DIR = os.path.dirname(
    os.path.abspath(__file__)
)

DATA_DIR = os.path.join(BASE_DIR, "data")

CUSTOMERS_CSV = os.path.join(
    DATA_DIR,
    "customers.csv"
)

CUSTOMER_HEADERS = [
    "customer_id",
    "full_name",
    "email",
    "password_hash",
    "created_at"
]

customer_lock = Lock()


# ================= INITIALIZE CSV =================

def init_customers_csv():

    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(CUSTOMERS_CSV):

        with open(
            CUSTOMERS_CSV,
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=CUSTOMER_HEADERS
            )

            writer.writeheader()


# ================= READ CUSTOMERS =================

def get_customers():

    with open(
        CUSTOMERS_CSV,
        "r",
        encoding="utf-8",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


# ================= FIND CUSTOMER =================

def find_customer_by_email(email):

    email = email.strip().lower()

    for customer in get_customers():

        if customer["email"] == email:

            return customer

    return None


def find_customer_by_id(customer_id):

    for customer in get_customers():

        if customer["customer_id"] == customer_id:

            return customer

    return None


# ================= REGISTER CUSTOMER =================

def register_customer(
    full_name,
    email,
    password,
    confirm_password
):

    full_name = full_name.strip()

    email = email.strip().lower()

    # Validate name

    if not 2 <= len(full_name) <= 100:

        return False, "Enter a valid full name."

    # Validate email

    if len(email) > 254 or not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):

        return False, "Enter a valid email address."

    # Validate password

    if not 12 <= len(password) <= 128:

        return False, (
            "Password must contain "
            "12 to 128 characters."
        )

    if password != confirm_password:

        return False, "Passwords do not match."

    # Hash password

    password_hash = generate_password_hash(
        password
    )

    # Prevent duplicate registrations

    with customer_lock:

        if find_customer_by_email(email):

            return False, (
                "Unable to register with this email. "
                "Try signing in."
            )

        # Generate unique customer ID

        customer_id = (
            "CUST-" + uuid.uuid4().hex.upper()
        )

        customer = {

            "customer_id": customer_id,

            "full_name": full_name,

            "email": email,

            "password_hash": password_hash,

            "created_at": datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S"
            )

        }

        # Save customer

        with open(
            CUSTOMERS_CSV,
            "a",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=CUSTOMER_HEADERS
            )

            writer.writerow(customer)

    return True, "Account created successfully."


# ================= AUTHENTICATE CUSTOMER =================

def authenticate_customer(email, password):

    if len(email) > 254 or len(password) > 128:

        return None

    customer = find_customer_by_email(email)

    if customer is None:

        return None

    if check_password_hash(
        customer["password_hash"],
        password
    ):

        return customer

    return None


# Initialize customer storage

init_customers_csv()
