import telebot
import time
import sqlite3
from telebot import types
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

API_TOKEN = "7753611465:AAHGF6-DlfuX-vFi28MYjxbq-PVJoJeHKJ0"
bot = telebot.TeleBot(API_TOKEN)

ADMIN_ID = 5767213888
DB_PATH = "bot_data.db"

# Required channels
required_channels = {
    "@redhat_REDHAT10": "Join Channel 1 📱",
    "@mines_signalsREDHAT69": "Join Channel 2 📱"
}

# Cache last message per user
last_message_per_user = {}

# ================== DB FUNCTIONS ==================
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def add_user(user_id):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users")
    users = [row[0] for row in c.fetchall()]
    conn.close()
    return users

# ================== MESSAGE HELPERS ==================
def edit_or_send_message(chat_id, text, reply_markup=None, parse_mode=None):
    """Edits last message if exists, else sends new one"""
    last_msg_id = last_message_per_user.get(chat_id)
    try:
        if last_msg_id:
            bot.edit_message_text(text, chat_id=chat_id, message_id=last_msg_id,
                                  reply_markup=reply_markup, parse_mode=parse_mode)
            return last_msg_id
    except:
        pass
    msg = bot.send_message(chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode)
    last_message_per_user[chat_id] = msg.message_id
    return msg.message_id

def has_joined_required_channels(user_id):
    status_dict = {}
    for channel in required_channels:
        try:
            member_status = bot.get_chat_member(channel, user_id)
            status_dict[channel] = '✅' if member_status.status not in ['left', 'kicked'] else '❌'
        except:
            status_dict[channel] = '❌'
    return status_dict

# ================== HANDLERS ==================
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    add_user(user_id)

    status = has_joined_required_channels(user_id)
    if all(v == '✅' for v in status.values()):
        show_platform_selection(message)
    else:
        ask_to_join_channels(message, status)

def ask_to_join_channels(message, status):
    markup = InlineKeyboardMarkup()
    for channel, stat in status.items():
        markup.add(InlineKeyboardButton(f"{stat} {required_channels[channel]}", url=f"https://t.me/{channel[1:]}"))
    markup.add(InlineKeyboardButton("✅ I've Joined", callback_data="check_channels"))
    edit_or_send_message(message.chat.id, "*You must join all channels first!*", reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == "check_channels")
def check_channels(call):
    user_id = call.from_user.id
    status = has_joined_required_channels(user_id)
    if all(s == '✅' for s in status.values()):
        show_platform_selection(call.message)
    else:
        bot.answer_callback_query(call.id, "❌ You still haven't joined all channels!")

def show_platform_selection(message):
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("1XBET", callback_data="platform_1xbet"),
        InlineKeyboardButton("MELBET", callback_data="platform_melbet")
    )
    edit_or_send_message(message.chat.id, "🎮 Select your platform first:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith("platform_"))
def handle_platform_selection(call):
    platform = call.data.split("_")[1]
    chat_id = call.message.chat.id
    promo_text = (
        "⚠️ Important: For 100% working, you must create a new account using our promo code:\n\n"
        "🔸 1xBet Promo Code: REDHAT10\n"
        "🔸 Melbet Promo Code: REDHAT10\n\n"
        "Without the Promo code, the hack may not work correctly.✅"
    )
    bot.edit_message_text(promo_text, chat_id=chat_id, message_id=call.message.message_id)
    time.sleep(5)
    send_game_menu(chat_id)

def send_game_menu(chat_id):
    markup = InlineKeyboardMarkup(row_width=2)
    markup.add(
        InlineKeyboardButton("🎯 Thimbles Hack", web_app=WebAppInfo(url="https://thimbles-production.up.railway.app/")),
        InlineKeyboardButton("🍏 Apple of Fortune", web_app=WebAppInfo(url="https://thimbles-production.up.railway.app/apple")),
        InlineKeyboardButton("🎰 Crash Hack", web_app=WebAppInfo(url="https://your-crash-url.com")),
        InlineKeyboardButton("🧠 Head Tails Hack", web_app=WebAppInfo(url="https://your-headtails-url.com")),
        InlineKeyboardButton("🪙 West Gold Hack", web_app=WebAppInfo(url="https://your-westgold-url.com"))
    )
    bot.send_photo(
        chat_id,
        photo="https://i.imgur.com/UfbySKy.jpeg",
        caption="🎮 Choose your game:",
        reply_markup=markup
    )

# ================== ADMIN PANEL ==================
@bot.message_handler(commands=['admin'])
def admin_panel(message):
    if message.from_user.id == ADMIN_ID:
        markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
        markup.add("📨 Send Broadcast")
        bot.send_message(message.chat.id, "Welcome to the admin panel:", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "📨 Send Broadcast" and m.from_user.id == ADMIN_ID)
def request_broadcast(message):
    bot.send_message(message.chat.id, "📩 Send the broadcast content:")
    bot.register_next_step_handler(message, broadcast_to_all)

def broadcast_to_all(message):
    users = get_all_users()
    count = 0
    for uid in users:
        try:
            if message.content_type == "text":
                bot.send_message(uid, message.text)
            elif message.content_type == "photo":
                bot.send_photo(uid, message.photo[-1].file_id, caption=message.caption or "")
            elif message.content_type == "video":
                bot.send_video(uid, message.video.file_id, caption=message.caption or "")
            elif message.content_type == "sticker":
                bot.send_sticker(uid, message.sticker.file_id)
            elif message.content_type == "document":
                bot.send_document(uid, message.document.file_id, caption=message.caption or "")
            count += 1
            time.sleep(0.3)
        except:
            continue
    bot.send_message(message.chat.id, f"✅ Broadcast sent to {count} users.")

@bot.message_handler(commands=['user'])
def user_count(message):
    if message.from_user.id == ADMIN_ID:
        bot.send_message(message.chat.id, f"👥 Total users: {len(get_all_users())}")

# ================== MAIN ==================
init_db()

# Safe polling (ignores unsupported updates like "story")
while True:
    try:
        bot.polling(none_stop=True, skip_pending=True)
    except Exception as e:
        print("Polling error:", e)
        time.sleep(5)
