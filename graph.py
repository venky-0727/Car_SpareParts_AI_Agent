
from typing import TypedDict, Literal
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt

from tools import llm, check_part, get_price


class CarPartsState(TypedDict, total=False):
    message: str
    intent: Literal["faq", "order", "other"]
    reply: str
    approved: bool


def classify_node(state: CarPartsState):
    message = state["message"].lower()

    if any(word in message for word in ["need", "buy", "want", "order"]):
        return {"intent": "order"}

    if any(word in message for word in ["price", "stock", "return", "warranty"]):
        return {"intent": "faq"}

    return {"intent": "other"}


def faq_node(state: CarPartsState):
    message = state["message"]

    if "price" in message.lower():
        result = get_price.invoke({"item": "brake pads"})
        return {"reply": result}

    return {"reply": "Please check with the owner for confirmed shop information."}


def order_node(state: CarPartsState):
    return {
        "reply": "Let's collect your name, car brand, model, year, spare part and quantity."
    }


def other_node(state: CarPartsState):
    return {
        "reply": "Hello! Welcome to our Car Spare Parts Shop. How can I help you?"
    }


builder = StateGraph(CarPartsState)

builder.add_node("classify", classify_node)
builder.add_node("faq", faq_node)
builder.add_node("order", order_node)
builder.add_node("other", other_node)

builder.add_edge(START, "classify")


def choose_next(state: CarPartsState):
    return state["intent"]


builder.add_conditional_edges(
    "classify",
    choose_next,
    {
        "faq": "faq",
        "order": "order",
        "other": "other"
    }
)

builder.add_edge("faq", END)
builder.add_edge("order", END)
builder.add_edge("other", END)

graph = builder.compile(checkpointer=InMemorySaver())

print("Car Spare Parts workflow created successfully!")
