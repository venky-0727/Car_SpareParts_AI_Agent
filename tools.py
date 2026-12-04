
from dotenv import load_dotenv
from langchain_groq import ChatGroq
import os

# Load environment variables
load_dotenv()

# Connect to Groq AI
llm = ChatGroq(
    model="openai/gpt-oss-120b",
    temperature=0.2,
    max_retries=3
)

# Car spare parts catalogue
PARTS = [
    "brake pads",
    "oil filters",
    "air filters",
    "clutch plates"
]

print("Car Spare Parts AI model connected!")


from langchain.tools import tool


@tool
def check_part(item: str) -> str:
    """Check whether a spare part is available in our catalogue."""
    item = item.lower().strip()

    if item.endswith("s"):
        item = item[:-1]

    catalogue = [part.rstrip("s") for part in PARTS]

    if item in catalogue:
        return f"{item} is listed in our catalogue."

    return f"{item} is not listed in our catalogue."


@tool
def get_price(item: str) -> str:
    """Handle customer price enquiries."""
    item = item.lower().strip()

    if item in PARTS:
        return "I'll check the price with the owner."

    return f"{item} is not listed in our catalogue."


@tool
def log_enquiry(
    customer_name: str,
    car_brand: str,
    car_model: str,
    year: int,
    part_name: str,
    quantity: int
) -> str:
    """Prepare a customer enquiry for saving after owner approval."""
    return (
        f"Enquiry details received for {customer_name}. "
        "Owner approval is required before saving."
    )


print("All three Car Spare Parts tools created successfully!")


import gspread
import os

# Connect to Google Sheets
gc = gspread.service_account(filename="credentials.json")

# Open the existing spreadsheet
sh = gc.open_by_key(os.getenv("SHEET_ID"))
ws = sh.sheet1

print("Google Sheets connected successfully!")

import os
import smtplib
from email.message import EmailMessage


def send_owner_email(enquiry: dict) -> str:
    """Send a car spare parts enquiry to the shop owner."""

    sender = os.getenv("GMAIL_ADDRESS")
    password = os.getenv("GMAIL_APP_PASSWORD")
    owner = os.getenv("OWNER_EMAIL")

    if not sender or not password or not owner:
        return "Gmail settings are missing from .env."

    email = EmailMessage()
    email["Subject"] = "New Car Spare Parts Enquiry"
    email["From"] = sender
    email["To"] = owner

    email.set_content(
        f"""
New customer enquiry:

Customer Name: {enquiry.get('customer_name', '')}
Car Brand: {enquiry.get('car_brand', '')}
Car Model: {enquiry.get('car_model', '')}
Year: {enquiry.get('year', '')}
Part Name: {enquiry.get('part_name', '')}
Quantity: {enquiry.get('quantity', '')}

Please review and confirm this enquiry.
"""
    )

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(sender, password)
            server.send_message(email)

        return "Enquiry email sent successfully!"

    except Exception as e:
        print("Email error:", e)
        return "Could not send the enquiry email."

def save_enquiry_to_sheet(enquiry: dict) -> str:
    """Save an owner-approved enquiry to Google Sheets."""

    try:
        ws.append_row([
            enquiry["customer_name"],
            enquiry["car_brand"],
            enquiry["car_model"],
            enquiry["year"],
            enquiry["part_name"],
            enquiry["quantity"],
            "Owner approved"
        ])

        return "Approved enquiry saved successfully!"

    except Exception as e:
        print("Google Sheets error:", e)
        return "Could not save the enquiry to Google Sheets."
