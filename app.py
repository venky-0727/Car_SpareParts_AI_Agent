
from graph import graph
import uuid


print("Welcome to Car Spare Parts AI Assistant!")

thread_id = str(uuid.uuid4())

config = {
    "configurable": {
        "thread_id": thread_id
    }
}

while True:
    message = input("\nCustomer: ").strip()

    if message.lower() == "quit":
        print("Thank you for visiting!")
        break

    if not message:
        continue

    try:
        result = graph.invoke(
            {"message": message},
            config
        )

        print("Bot:", result.get("reply", "Please try again."))

    except Exception as e:
        print("Bot: Sorry, something went wrong.")
        print("Error:", e)
