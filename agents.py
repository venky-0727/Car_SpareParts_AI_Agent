
from langchain.agents import create_agent

from tools import llm, check_part, get_price
from pydantic import BaseModel, Field
from typing import Optional


class EnquiryDetails(BaseModel):
    customer_name: Optional[str] = None
    car_brand: Optional[str] = None
    car_model: Optional[str] = None
    year: Optional[int] = None
    part_name: Optional[str] = None
    quantity: Optional[int] = None
    save_requested: bool = False


enquiry_extractor = llm.with_structured_output(
    EnquiryDetails,
    method="json_schema"
)

print("Enquiry details extractor created!")


SALES_SYSTEM = """
You are a friendly Sales Assistant for a Car Spare Parts Shop.

Our catalogue contains:
- Brake pads
- Oil filters
- Air filters
- Clutch plates

RULES:
1. Use check_part to check whether a requested part is listed.
2. Use get_price for price enquiries.
3. Never invent prices or stock availability.
4. Never guarantee vehicle compatibility.
5. Collect these details for a customer enquiry:
   - Customer name
   - Car brand
   - Car model
   - Manufacturing year
   - Spare part name
   - Quantity
6. Ask for missing details one at a time.
7. Never save an enquiry without the customer's permission.
8. Tell customers that final confirmation comes from the owner.
9. Never invent warranty, return, refund or delivery policies.
10. Keep replies short and friendly.
"""


sales_agent = create_agent(
    model=llm,
    tools=[check_part, get_price],
    system_prompt=SALES_SYSTEM
)




def sales(state: dict) -> dict:
    messages = list(state.get("chat_history", []))

    messages.append({
        "role": "user",
        "content": state["message"]
    })

    # Let the Sales Agent respond to the customer
    result = sales_agent.invoke({
        "messages": messages
    })

    updated_history = result["messages"]
    reply = updated_history[-1].content

    # Extract enquiry details from the conversation
    conversation = "\n".join(
        f"{msg.type}: {msg.content}"
        for msg in updated_history
        if isinstance(msg.content, str)
    )

    details = enquiry_extractor.invoke(
        "Extract only details explicitly provided by the customer "
        "from this conversation. Do not guess missing details. "
        "Set save_requested to true only if the customer explicitly "
        "asked to save or record the enquiry.\n\n"
        + conversation
    )

    order = details.model_dump(exclude={"save_requested"})

    return {
        "reply": reply,
        "chat_history": updated_history,
        "order": order,
        "save_requested": details.save_requested,
        "done": state.get("done", []) + ["sales"]
    }


print("Sales Agent connected to enquiry extractor!")

from langchain.agents import create_agent

MARKETING_SYSTEM = """
You are the Marketing Assistant for a Car Spare Parts Shop.

Your job is to:
1. Write attractive promotional messages.
2. Promote only these catalogue items:
   - Brake pads
   - Oil filters
   - Air filters
   - Clutch plates
3. Never invent prices, discounts or offers.
4. Never claim stock availability without confirmation.
5. Keep promotional messages short and friendly.
"""

marketing_agent = create_agent(
    model=llm,
    tools=[],
    system_prompt=MARKETING_SYSTEM
)

print("Car Spare Parts Marketing Agent created successfully!")


from langgraph.types import interrupt


def owner_approval(state: dict) -> dict:
    answer = interrupt({
        "message": "The owner must review this spare parts enquiry.",
        "enquiry": state.get("order", {})
    })

    approved = answer == "yes"

    return {
        "approved": approved
    }


print("Owner Approval Agent created successfully!")




from tools import save_enquiry_to_sheet, send_owner_email


def operations(state: dict) -> dict:
    order = state.get("order", {})

    if not state.get("approved"):
        return {
            "reply": "This enquiry has not been approved by the owner."
        }

    # Save the approved enquiry
    sheet_result = save_enquiry_to_sheet(order)

    if "successfully" not in sheet_result:
        return {
            "reply": (
                "The owner approved your enquiry, "
                "but saving it to Google Sheets failed. "
                "Please contact the owner."
            )
        }

    # Send email notification
    email_result = send_owner_email(order)

    return {
        "reply": (
            "Your enquiry has been approved and saved! "
            "The owner has been notified by email."
            if "successfully" in email_result
            else
            "Your enquiry has been approved and saved, "
            "but the email notification could not be sent."
        ),
        "done": state.get("done", []) + ["operations"]
    }


print("Operations Agent connected to Sheets and Gmail!")

def decline(state: dict) -> dict:
    return {
        "reply": (
            "Sorry, the owner could not approve your spare parts "
            "enquiry at this time. Please contact the shop for details."
        ),
        "done": state.get("done", []) + ["decline"]
    }


print("Car Spare Parts Decline Agent created successfully!")
