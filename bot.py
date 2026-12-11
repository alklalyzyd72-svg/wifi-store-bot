import sqlite3
import telebot
from telebot import types

BOT_TOKEN = "9198585099:AAG2_LienrHwL8rsyYpZXN8AE8-1hs4a4Oc"
ADMIN_ID = 1638687860
ADMIN_USERNAME = "@R_Z_1_9"

NETWORKS = {"hala": "هلا نت", "ghazza": "غزة نت"}

NETWORK_PRICES = {
    "hala": [100, 200, 300, 500, 1000, 2000, 3000, 5000],
    "ghazza": [100, 200, 300, 500, 1000, 1500, 2500, 5000],
}

PAYMENT_METHODS = {
    "kuraimi": {"name": "الكريمي (ريال يمني)", "label": "رقم الحساب", "acc_name": "زيد حسن سالم الكلالي", "acc_num": "3156288453"},
    "busairi": {"name": "البسيري", "label": "رقم الحساب", "acc_name": "زيد حسن سالم الكلالي", "acc_num": "231034574"},
    "alamqi": {"name": "العمقي", "label": "رقم الجوال", "acc_name": "زيد حسن سالم الكلالي", "acc_num": "781442392"},
    "bindol": {"name": "بن دول", "label": "رقم الجوال", "acc_name": "زيد حسن سالم الكلالي", "acc_num": "781442392"},
}

DB_NAME = "wifi_store.db"
bot = telebot.TeleBot(BOT_TOKEN)


def get_db():
    conn = sqlite3.connect(DB_NAME, timeout=30)
    return conn, conn.cursor()


def init_db():
    conn, cursor = get_db()
    cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id INTEGER PRIMARY KEY, balance INTEGER DEFAULT 0)")
    cursor.execute("CREATE TABLE IF NOT EXISTS cards (id INTEGER PRIMARY KEY AUTOINCREMENT, network TEXT DEFAULT 'hala', category INTEGER, card_code TEXT, is_sold INTEGER DEFAULT 0)")
    cursor.execute("CREATE TABLE IF NOT EXISTS topups (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount INTEGER, method TEXT DEFAULT '', status TEXT DEFAULT 'pending')")
    conn.commit()
    conn.close()


init_db()


def ensure_user(user_id):
    conn, cursor = get_db()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0)", (user_id,))
    conn.commit()
    conn.close()


def get_balance(user_id):
    ensure_user(user_id)
    conn, cursor = get_db()
    cursor.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else 0


def main_menu():
    m = types.ReplyKeyboardMarkup(resize_keyboard=True)
    m.row("📶 شراء كرت", "💰 شحن الرصيد")
    m.row("💼 رصيدي")
    return m


def net_markup():
    m = types.InlineKeyboardMarkup()
    m.row(types.InlineKeyboardButton("📡 هلا نت", callback_data="net_hala"), types.InlineKeyboardButton("📡 غزة نت", callback_data="net_ghazza"))
    return m


def pay_markup():
    m = types.InlineKeyboardMarkup()
    m.row(types.InlineKeyboardButton("🏦 الكريمي", callback_data="method_kuraimi"), types.InlineKeyboardButton("🏦 البسيري", callback_data="method_busairi"))
    m.row(types.InlineKeyboardButton("🏦 العمقي", callback_data="method_alamqi"), types.InlineKeyboardButton("🏦 بن دول", callback_data="method_bindol"))
    return m


pending_topups = {}


@bot.message_handler(commands=["start"])
def start_cmd(message):
    ensure_user(message.from_user.id)
    bot.send_message(message.chat.id, f"أهلاً بك في بوت بيع كروت الواي فاي 📶\nشحن الرصيد يدوياً عبر {ADMIN_USERNAME}", reply_markup=main_menu())


@bot.message_handler(func=lambda m: m.text == "💼 رصيدي")
def balance_cmd(message):
    bot.send_message(message.chat.id, f"💼 رصيدك الحالي: {get_balance(message.from_user.id)} ريال")


@bot.message_handler(func=lambda m: m.text == "📶 شراء كرت")
def buy_net_cmd(message):
    bot.send_message(message.chat.id, "اختر الشبكة المطلوبة:", reply_markup=net_markup())


@bot.callback_query_handler(func=lambda call: call.data == "back_networks")
def back_net_cb(call):
    bot.edit_message_text("اختر الشبكة المطلوبة:", call.message.chat.id, call.message.message_id, reply_markup=net_markup())
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("net_"))
def buy_cat_cb(call):
    net_key = call.data.split("_", 1)[1]
    net_name = NETWORKS.get(net_key)
    prices = NETWORK_PRICES.get(net_key)
    if not net_name or not prices:
        return
    conn, cursor = get_db()
    m = types.InlineKeyboardMarkup()
    for cat in prices:
        cursor.execute("SELECT COUNT(*) FROM cards WHERE network=? AND category=? AND is_sold=0", (net_key, cat))
        m.add(types.InlineKeyboardButton(f"فئة {cat} ريال (متوفر: {cursor.fetchone()[0]})", callback_data=f"buy_{net_key}_{cat}"))
    conn.close()
    m.add(types.InlineKeyboardButton("🔙 تغيير الشبكة", callback_data="back_networks"))
    bot.edit_message_text(f"📡 الشبكة: <b>{net_name}</b>\nاختر الفئة:", call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=m)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("buy_"))
def buy_card_cb(call):
    _, net_key, cat_s = call.data.split("_")
    cat = int(cat_s)
    net_name = NETWORKS.get(net_key)
    prices = NETWORK_PRICES.get(net_key, [])
    if not net_name or cat not in prices:
        bot.answer_callback_query(call.id, "فئة غير متاحة لهذه الشبكة", show_alert=True)
        return
    uid = call.from_user.id
    if get_balance(uid) < cat:
        bot.answer_callback_query(call.id, "رصيدك غير كافٍ!", show_alert=True)
        return
    conn, cursor = get_db()
    cursor.execute("SELECT id, card_code FROM cards WHERE network=? AND category=? AND is_sold=0 ORDER BY id ASC LIMIT 1", (net_key, cat))
    card = cursor.fetchone()
    if not card:
        conn.close()
        bot.answer_callback_query(call.id, "الفئة غير متوفرة حالياً", show_alert=True)
        return
    cursor.execute("UPDATE cards SET is_sold=1 WHERE id=?", (card[0],))
    cursor.execute("UPDATE users SET balance=balance-? WHERE user_id=?", (cat, uid))
    conn.commit()
    conn.close()
    bot.answer_callback_query(call.id, "تم الشراء ✅")
    bot.send_message(call.message.chat.id, f"✅ كرت <b>{net_name}</b> فئة <b>{cat}</b>:\n<code>{card[1]}</code>\n💼 رصيدك: {get_balance(uid)} ريال", parse_mode="HTML")


@bot.message_handler(func=lambda m: m.text == "💰 شحن الرصيد")
def topup_cmd(message):
    ensure_user(message.from_user.id)
    bot.send_message(message.chat.id, f"💳 اختر وسيلة التحويل:\n📩 الإدارة: {ADMIN_USERNAME}", reply_markup=pay_markup())


@bot.callback_query_handler(func=lambda call: call.data == "back_methods")
def back_pay_cb(call):
    bot.edit_message_text(f"💳 اختر وسيلة التحويل:\n📩 الإدارة: {ADMIN_USERNAME}", call.message.chat.id, call.message.message_id, reply_markup=pay_markup())
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("method_"))
def show_pay_cb(call):
    info = PAYMENT_METHODS[call.data.split("_", 1)[1]]
    m = types.InlineKeyboardMarkup()
    m.add(types.InlineKeyboardButton("✅ شحن", callback_data=f"charge_{call.data.split('_', 1)[1]}"))
    m.add(types.InlineKeyboardButton("🔙 تغيير الوسيلة", callback_data="back_methods"))
    bot.edit_message_text(f"💳 <b>{info['name']}</b>\n• الاسم: {info['acc_name']}\n• {info['label']}: <code>{info['acc_num']}</code>\n\nحوّل ثم اضغط (✅ شحن):", call.message.chat.id, call.message.message_id, parse_mode="HTML", reply_markup=m)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("charge_"))
def ask_amt_cb(call):
    info = PAYMENT_METHODS[call.data.split("_", 1)[1]]
    pending_topups[call.from_user.id] = {"method": info["name"]}
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, f"الوسيلة: <b>{info['name']}</b>\nاكتب المبلغ (أرقام فقط):", parse_mode="HTML")
    bot.register_next_step_handler(msg, get_amt_step)


def get_amt_step(message):
    uid = message.from_user.id
    if uid not in pending_topups or not message.text or not message.text.isdigit() or int(message.text) <= 0:
        pending_topups.pop(uid, None)
        bot.send_message(message.chat.id, "❌ أدخل مبلغاً صحيحاً وأعد المحاولة من (💰 شحن الرصيد).")
        return
    pending_topups[uid]["amount"] = int(message.text)
    msg = bot.send_message(message.chat.id, "أرسل الآن صورة السند:")
    bot.register_next_step_handler(msg, get_rec_step)


def get_rec_step(message):
    uid = message.from_user.id
    data = pending_topups.pop(uid, None)
    if not data or "amount" not in data or not message.photo:
        bot.send_message(message.chat.id, "❌ أرسل صورة السند بشكل صحيح وأعد المحاولة.")
        return
    conn, cursor = get_db()
    cursor.execute("INSERT INTO topups (user_id, amount, method, status) VALUES (?, ?, ?, 'pending')", (uid, data["amount"], data["method"]))
    tid = cursor.lastrowid
    conn.commit()
    conn.close()
    m = types.InlineKeyboardMarkup()
    m.row(types.InlineKeyboardButton("✅ موافقة", callback_data=f"approve_{tid}"), types.InlineKeyboardButton("❌ رفض", callback_data=f"reject_{tid}"))
    bot.send_photo(ADMIN_ID, message.photo[-1].file_id, caption=f"📥 طلب #{tid}\n👤 {uid}\n🏦 {data['method']}\n💵 {data['amount']} ريال\n/add_balance {uid} {data['amount']}", reply_markup=m)
    bot.send_message(message.chat.id, f"⏳ تم إرسال طلبك للمراجعة لدى {ADMIN_USERNAME}.")


@bot.callback_query_handler(func=lambda call: call.data.startswith(("approve_", "reject_")))
def admin_cb(call):
    if call.from_user.id != ADMIN_ID:
        return
    act, tid = call.data.split("_")
    conn, cursor = get_db()
    cursor.execute("SELECT user_id, amount, status FROM topups WHERE id=?", (int(tid),))
    row = cursor.fetchone()
    if not row or row[2] != "pending":
        conn.close()
        return
    uid, amt, _ = row
    if act == "approve":
        cursor.execute("UPDATE topups SET status='approved' WHERE id=?", (int(tid),))
        cursor.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (amt, uid))
        conn.commit()
        conn.close()
        bot.send_message(uid, f"✅ تمت الموافقة على شحن {amt} ريال. رصيدك: {get_balance(uid)} ريال")
        bot.answer_callback_query(call.id, "تمت الإضافة ✅")
    else:
        cursor.execute("UPDATE topups SET status='rejected' WHERE id=?", (int(tid),))
        conn.commit()
        conn.close()
        bot.send_message(uid, f"❌ تم رفض طلب الشحن، تواصل مع {ADMIN_USERNAME}.")
        bot.answer_callback_query(call.id, "تم الرفض ❌")


@bot.message_handler(commands=["add_balance"])
def add_bal_cmd(message):
    if message.from_user.id != ADMIN_ID:
        return
    p = message.text.split()
    if len(p) != 3 or not p[1].isdigit():
        return
    uid, delta = int(p[1]), int(p[2])
    ensure_user(uid)
    conn, cursor = get_db()
    cursor.execute("UPDATE users SET balance=balance+? WHERE user_id=?", (delta, uid))
    conn.commit()
    conn.close()
    bot.send_message(message.chat.id, f"✅ رصيد {uid} الآن: {get_balance(uid)} ريال")


@bot.message_handler(commands=["add_cards"])
def add_cards_cmd(message):
    if message.from_user.id != ADMIN_ID:
        return
    parts = message.text.split("\n", 1)
    h = parts[0].split()
    if len(h) < 3 or len(parts) < 2 or h[1].lower() not in NETWORKS or not h[2].isdigit():
        return
    net_key, cat = h[1].lower(), int(h[2])
    lines = [(net_key, cat, x.strip()) for x in parts[1].splitlines() if x.strip()]
    if not lines:
        return
    conn, cursor = get_db()
    cursor.executemany("INSERT INTO cards (network, category, card_code, is_sold) VALUES (?, ?, ?, 0)", lines)
    conn.commit()
    conn.close()
    bot.send_message(message.chat.id, f"✅ تمت إضافة {len(lines)} كرت ({NETWORKS[net_key]} - {cat})")


@bot.message_handler(commands=["stock"])
def stock_cmd(message):
    if message.from_user.id != ADMIN_ID:
        return
    conn, cursor = get_db()
    txt = "📦 المخزون:\n"
    for nk, nn in NETWORKS.items():
        txt += f"\n📡 <b>{nn}</b>:\n"
        for cat in NETWORK_PRICES.get(nk, []):
            cursor.execute("SELECT COUNT(*) FROM cards WHERE network=? AND category=? AND is_sold=0", (nk, cat))
            txt += f"• {cat}: {cursor.fetchone()[0]}\n"
    conn.close()
    bot.send_message(message.chat.id, txt, parse_mode="HTML")


print("Bot is running...")
bot.infinity_polling(skip_pending=True)
