from flask import Flask, request
import requests
import sqlite3
import random
import time
import os

app = Flask(__name__)

TOKEN = os.getenv("TOKEN")
BASE_URL = f"https://tapi.bale.ai/bot{TOKEN}"

db = sqlite3.connect("economy.db", check_same_thread=False)
cur = db.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users(
    user_id INTEGER PRIMARY KEY,
    name TEXT,
    wallet INTEGER DEFAULT 0,
    bank INTEGER DEFAULT 0,
    last_work INTEGER DEFAULT 0
)
""")
db.commit()


def send_message(chat_id, text):
    requests.post(
        f"{BASE_URL}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": text
        }
    )


def get_user(user_id, name):
    cur.execute(
        "INSERT OR IGNORE INTO users(user_id,name) VALUES(?,?)",
        (user_id, name)
    )
    db.commit()


def work(user_id):
    cur.execute(
        "SELECT last_work FROM users WHERE user_id=?",
        (user_id,)
    )

    last = cur.fetchone()[0]

    now = int(time.time())

    if now - last < 3600:
        remain = 3600 - (now - last)
        mins = remain // 60

        return f"⏳ باید {mins} دقیقه دیگر صبر کنی."

    salary = random.randint(100, 500)

    cur.execute(
        """
        UPDATE users
        SET wallet = wallet + ?,
            last_work = ?
        WHERE user_id=?
        """,
        (salary, now, user_id)
    )

    db.commit()

    return f"💼 کار کردی و {salary} سکه گرفتی."


def bank(user_id):
    cur.execute(
        "SELECT wallet,bank FROM users WHERE user_id=?",
        (user_id,)
    )

    wallet, bank_money = cur.fetchone()

    return (
        f"💰 کیف پول: {wallet}\n"
        f"🏦 بانک: {bank_money}"
    )


def deposit(user_id, amount):
    cur.execute(
        "SELECT wallet FROM users WHERE user_id=?",
        (user_id,)
    )

    wallet = cur.fetchone()[0]

    if amount > wallet:
        return "❌ موجودی کیف پول کافی نیست."

    cur.execute(
        """
        UPDATE users
        SET wallet = wallet - ?,
            bank = bank + ?
        WHERE user_id=?
        """,
        (amount, amount, user_id)
    )

    db.commit()

    return f"✅ {amount} سکه واریز شد."


def withdraw(user_id, amount):
    cur.execute(
        "SELECT bank FROM users WHERE user_id=?",
        (user_id,)
    )

    bank_money = cur.fetchone()[0]

    if amount > bank_money:
        return "❌ موجودی بانک کافی نیست."

    cur.execute(
        """
        UPDATE users
        SET bank = bank - ?,
            wallet = wallet + ?
        WHERE user_id=?
        """,
        (amount, amount, user_id)
    )

    db.commit()

    return f"✅ {amount} سکه برداشت شد."


def profile(user_id, name):
    cur.execute(
        "SELECT wallet,bank FROM users WHERE user_id=?",
        (user_id,)
    )

    wallet, bank_money = cur.fetchone()

    return (
        f"👤 نام: {name}\n"
        f"🆔 {user_id}\n\n"
        f"💰 کیف پول: {wallet}\n"
        f"🏦 بانک: {bank_money}"
    )


@app.route("/", methods=["GET"])
def home():
    return "Bot Online"


@app.route("/", methods=["POST"])
def webhook():

    update = request.json

    try:
        message = update["message"]

        chat_id = message["chat"]["id"]
        text = message.get("text", "")

        user_id = message["from"]["id"]
        name = message["from"]["first_name"]

        get_user(user_id, name)

        if text == "/کار":
            send_message(chat_id, work(user_id))

        elif text == "/بانک":
            send_message(chat_id, bank(user_id))

        elif text == "/پروفایل":
            send_message(chat_id, profile(user_id, name))

        elif text.startswith("/واریز"):

            try:
                amount = int(text.split()[1])
                send_message(
                    chat_id,
                    deposit(user_id, amount)
                )
            except:
                send_message(
                    chat_id,
                    "استفاده:\n/واریز 100"
                )

        elif text.startswith("/برداشت"):

            try:
                amount = int(text.split()[1])
                send_message(
                    chat_id,
                    withdraw(user_id, amount)
                )
            except:
                send_message(
                    chat_id,
                    "استفاده:\n/برداشت 100"
                )

    except Exception as e:
        print(e)

    return "ok"


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
    )
