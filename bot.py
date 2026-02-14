# -*- coding: utf-8 -*-
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

TOKEN = os.getenv("8138244858:AAHyJxFys4ra2hbozjMKa1uPYSgqTYfOP70")

POINTS_PER_VIEW = 5
BOOST_COST = 20

# ---------------- DATABASE ---------------- #

conn = sqlite3.connect("viewsboost.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    points INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS reels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    link TEXT
)
""")

conn.commit()

# ---------------- FUNCTIONS ---------------- #

def add_user(user_id):
    cursor.execute("SELECT * FROM users WHERE user_id=?", (user_id,))
    if not cursor.fetchone():
        cursor.execute("INSERT INTO users (user_id, points) VALUES (?, 0)", (user_id,))
        conn.commit()

def get_points(user_id):
    cursor.execute("SELECT points FROM users WHERE user_id=?", (user_id,))
    result = cursor.fetchone()
    return result[0] if result else 0

def update_points(user_id, amount):
    cursor.execute("UPDATE users SET points = points + ? WHERE user_id=?", (amount, user_id))
    conn.commit()

def add_reel(user_id, link):
    cursor.execute("INSERT INTO reels (user_id, link) VALUES (?, ?)", (user_id, link))
    conn.commit()

def get_random_reel():
    cursor.execute("SELECT id, link FROM reels ORDER BY RANDOM() LIMIT 1")
    return cursor.fetchone()

def remove_reel(reel_id):
    cursor.execute("DELETE FROM reels WHERE id=?", (reel_id,))
    conn.commit()

# ---------------- BOT HANDLERS ---------------- #

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    add_user(user_id)

    keyboard = [
        [InlineKeyboardButton("ðﾟﾒﾰ Earn Points", callback_data="earn")],
        [InlineKeyboardButton("ðﾟﾚﾀ Boost Reel", callback_data="boost")],
        [InlineKeyboardButton("ðﾟﾓﾊ My Points", callback_data="points")],
    ]

    await update.message.reply_text(
        "ðﾟﾔﾥ Welcome to Views Boost!\n\n"
        "Earn points by watching reels.\n"
        "Use points to boost your reel.",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id

    if query.data == "points":
        await query.edit_message_text(f"ðﾟﾒﾰ You have {get_points(user_id)} points.")

    elif query.data == "boost":
        if get_points(user_id) < BOOST_COST:
            await query.edit_message_text("❌ Not enough points.")
        else:
            update_points(user_id, -BOOST_COST)
            context.user_data["waiting_for_link"] = True
            await query.edit_message_text("ðﾟﾓﾩ Send your Instagram reel link.")

    elif query.data == "earn":
        reel = get_random_reel()
        if not reel:
            await query.edit_message_text("ðﾟﾘﾔ No reels available.")
            return

        reel_id, link = reel
        keyboard = [[InlineKeyboardButton("✅ Done", callback_data=f"done_{reel_id}")]]

        await query.edit_message_text(
            f"ðﾟﾎﾬ Watch & like this reel:\n{link}",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )

    elif query.data.startswith("done_"):
        reel_id = int(query.data.split("_")[1])
        update_points(user_id, POINTS_PER_VIEW)
        remove_reel(reel_id)

        await query.edit_message_text(
            f"ðﾟﾎﾉ +{POINTS_PER_VIEW} points added!\nTotal: {get_points(user_id)}"
        )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if context.user_data.get("waiting_for_link"):
        link = update.message.text

        if "instagram.com" not in link:
            await update.message.reply_text("❌ Invalid Instagram link.")
            return

        add_reel(user_id, link)
        context.user_data["waiting_for_link"] = False
        await update.message.reply_text("ðﾟﾚﾀ Reel added to boost queue!")

# ---------------- MAIN ---------------- #

def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Views Boost Bot Running...")
    app.run_polling()

if __name__ == "__main__":
    main()
