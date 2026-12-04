
from langgraph.types import Command
import os
import uuid
import asyncio
from dotenv import load_dotenv
from teams import graph

from dotenv import load_dotenv
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)

from teams import graph
print("UPDATED CAR SPARE PARTS BOT LOADED!")


load_dotenv()


TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0"))

# Keep pending approvals while the bot is running
pending_approvals = {}


async def send_approval_request(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    result: dict,
    thread_id: str
):
    interruptions = result.get("__interrupt__", [])

    if not interruptions:
        return False

    interruption = interruptions[0]
    details = interruption.value.get("enquiry", result.get("order", {}))

    keyboard = [
        [
            InlineKeyboardButton(
                "Approve",
                callback_data=f"approve:{thread_id}"
            ),
            InlineKeyboardButton(
                "Decline",
                callback_data=f"decline:{thread_id}"
            )
        ]
    ]

    pending_approvals[thread_id] = {
        "customer_chat_id": update.effective_chat.id
    }

    await context.bot.send_message(
        chat_id=OWNER_CHAT_ID,
        text=(
            "New Car Spare Parts Enquiry\n\n"
            f"Customer: {details.get('customer_name', '')}\n"
            f"Car: {details.get('car_brand', '')} "
            f"{details.get('car_model', '')}\n"
            f"Year: {details.get('year', '')}\n"
            f"Part: {details.get('part_name', '')}\n"
            f"Quantity: {details.get('quantity', '')}\n\n"
            "Please review this enquiry."
        ),
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

    await update.effective_message.reply_text(
        "Your enquiry details are ready. I've sent them to the owner "
        "for review. Please wait for confirmation."
    )

    return True


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["thread_id"] = str(uuid.uuid4())

    await update.message.reply_text(
        "Welcome to Car Spare Parts Assistant! 🚗\n"
        "Tell me which spare part you need."
    )



async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.message.text

    if "thread_id" not in context.user_data:
        context.user_data["thread_id"] = str(uuid.uuid4())

    thread_id = context.user_data["thread_id"]

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    try:
        result = await asyncio.to_thread(
            graph.invoke,
            {
                "message": message,
                "done": []
            },
            config
        )

        # Check whether the graph is waiting for owner approval
        interruptions = result.get("__interrupt__", [])

        if interruptions:
            await send_approval_request(
                update,
                context,
                result,
                thread_id
            )
            return

        reply = result.get(
            "reply",
            "Sorry, please try again."
        )

        await update.message.reply_text(reply)

    
    except Exception as e:
        import traceback

        print("BOT ERROR:", repr(e))
        traceback.print_exc()

        await update.message.reply_text(
            f"Bot error: {type(e).__name__}: {e}"
        )

def main():
    if not TOKEN:
        raise ValueError("Telegram token not found in .env")

    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(
    CallbackQueryHandler(approval_callback)
)

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    print("Car Spare Parts AI Telegram Bot is running!")

    app.run_polling()


async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    await update.message.reply_text(
        f"Your Telegram ID is: {user_id}"
    )


async def approval_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    await query.answer()

    # Only the configured owner can approve or decline
    if query.from_user.id != OWNER_CHAT_ID:
        await query.answer(
            "You are not authorized to approve this enquiry.",
            show_alert=True
        )
        return

    action, thread_id = query.data.split(":", 1)

    if action not in ["approve", "decline"]:
        return

    pending = pending_approvals.get(thread_id)

    if not pending:
        await query.edit_message_text(
            "This approval request is no longer available."
        )
        return

    answer = "yes" if action == "approve" else "no"

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    try:
        result = await asyncio.to_thread(
            graph.invoke,
            Command(resume=answer),
            config
        )

        customer_chat_id = pending["customer_chat_id"]
        reply = result.get(
            "reply",
            "Your enquiry has been reviewed by the owner."
        )

        await context.bot.send_message(
            chat_id=customer_chat_id,
            text=reply
        )

        await query.edit_message_text(
            f"Enquiry {action}d successfully."
        )

        pending_approvals.pop(thread_id, None)

    except Exception as e:
        print("Approval error:", e)
        await query.message.reply_text(
            "Could not process this approval. Please check the bot terminal."
        )
if __name__ == "__main__":
    main()
