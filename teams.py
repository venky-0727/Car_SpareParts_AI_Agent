
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver

from agents import (
    sales,
    marketing_agent,
    owner_approval,
    operations,
    decline
)


class TeamState(TypedDict, total=False):
    message: str
    reply: str
    order: dict
    approved: bool
    done: list
    next: str
    chat_history: list
    save_requested: bool
    chat_history: list





def supervisor(state: TeamState) -> dict:
    order = state.get("order", {})
    done = state.get("done", [])

    # Stop after processing
    if "operations" in done or "decline" in done:
        return {"next": "FINISH"}

    # Route the first customer message to the correct agent
    if "sales" not in done and "marketing" not in done:
        if state["message"].strip().lower().startswith("owner:"):
            return {"next": "marketing"}
        return {"next": "sales"}

    # Check whether all enquiry details are collected
    required_fields = [
        "customer_name",
        "car_brand",
        "car_model",
        "year",
        "part_name",
        "quantity"
    ]

    complete = all(
        order.get(field) not in (None, "")
        for field in required_fields
    )

    # Owner approval workflow
    if complete and state.get("save_requested") is True:
        if state.get("approved") is True:
            return {"next": "operations"}

        if state.get("approved") is False:
            return {"next": "decline"}

        return {"next": "owner_approval"}

    return {"next": "FINISH"}

def sales_node(state: TeamState) -> dict:
    return sales(state)


def other_node(state: TeamState) -> dict:
    return {
        "reply": "Hello! Welcome to our Car Spare Parts Shop. How can I help you?"
    }
def marketing_node(state: TeamState) -> dict:
    message = state["message"].removeprefix("Owner:").strip()

    result = marketing_agent.invoke({
        "messages": [
            {"role": "user", "content": message}
        ]
    })

    return {
        "reply": result["messages"][-1].content,
        "done": state.get("done", []) + ["marketing"]
    }


builder = StateGraph(TeamState)

builder.add_node("supervisor", supervisor)
builder.add_node("sales", sales_node)
builder.add_node("marketing", marketing_node)
builder.add_node("owner_approval", owner_approval)
builder.add_node("operations", operations)
builder.add_node("decline", decline)
builder.add_node("other", other_node)

builder.add_edge(START, "supervisor")

builder.add_conditional_edges(
    "supervisor",
    lambda state: state["next"],
    {
        "sales": "sales",
        "marketing": "marketing",
        "owner_approval": "owner_approval",
        "operations": "operations",
        "decline": "decline",
        "other": "other",
        "FINISH": END
    }
)

for name in [
    "sales",
    "marketing",
    "owner_approval",
    "operations",
    "decline"
]:
    builder.add_edge(name, "supervisor")
    builder.add_edge("other", "supervisor")


graph = builder.compile(
    checkpointer=InMemorySaver()
)

print("Car Spare Parts AI Team created successfully!")

