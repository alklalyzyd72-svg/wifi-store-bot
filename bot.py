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
    if getattr(locals().get("message"), "from_user", None) and message.from_user.id == ADMIN_ID:
        m.add(types.KeyboardButton("🎛 لوحة التحكم"))
    elif locals().get("user_id") == ADMIN_ID:
        m.add(types.KeyboardButton("🎛 لوحة التحكم"))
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





def _insert_net_cards(message, prefix, net_name):
    body = message.text.split(prefix, 1)[1].strip()
    tokens = body.replace("(", " ").replace(")", " ").replace(",", " ").split()
    if len(tokens) < 2 or not tokens[0].isdigit():
        bot.reply_to(
            message,
            f"أرسل الفئة ثم الأكواد في رسالة واحدة:\n{prefix} 100 111222 333444"
        )
        return
    cat = int(tokens[0])
    codes = tokens[1:]
    added = 0
    try:
        conn = sqlite3.connect("wifi_store.db")
        cur = conn.cursor()
        for c in codes:
            cur.execute(
                "INSERT INTO cards (network, category, card_code, is_sold) VALUES (?, ?, ?, 0)",
                (net_name, cat, c)
            )
            added += 1
        conn.commit()
        conn.close()
        bot.reply_to(message, f"تم شحن {added} كرت ({net_name}) للفئة {cat}.")
    except Exception as e:
        bot.reply_to(message, f"خطأ أثناء الشحن: {e}")

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("شحن غزة:") and getattr(m.from_user, "id", None) == 1638687860)
def cmd_owner_add_gaza(message):
    _insert_net_cards(message, "شحن غزة:", "gaza")

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("شحن هلا:") and getattr(m.from_user, "id", None) == 1638687860)
def cmd_owner_add_hala(message):
    _insert_net_cards(message, "شحن هلا:", "hala")

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("شحن:") and getattr(m.from_user, "id", None) == 1638687860)
def cmd_owner_add_cards(message):
    body = message.text.split("شحن:", 1)[1].strip()
    parts = body.split()
    if len(parts) < 2 or not parts[0].isdigit():
        bot.reply_to(message, "الصيغة الصحيحة:\nشحن: [الفئة] [كود1] [كود2]\nمثال:\nشحن: 100 123456 789012")
        return
    cat = int(parts[0])
    codes = parts[1:]
    added = 0
    try:
        conn = sqlite3.connect("wifi_store.db")
        cur = conn.cursor()
        for c in codes:
            cur.execute(
                "INSERT INTO cards (category, card_code, is_sold) VALUES (?, ?, 0)",
                (cat, c)
            )
            added += 1
        conn.commit()
        conn.close()
        bot.reply_to(message, f"تمت إضافة {added} كرت بنجاح إلى الفئة {cat}.")
    except Exception as e:
        bot.reply_to(message, f"حدث خطأ أثناء إضافة الكروت: {e}")

@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("بث:") and getattr(m.from_user, "id", None) == 1638687860)
def cmd_owner_bth_top(message):
    print("BTH_RECEIVED_FROM_OWNER", flush=True)
    txt = message.text.split("بث:", 1)[1].strip()
    if not txt:
        bot.reply_to(message, "اكتب الرسالة بعد بث:\nمثال:\nبث: أهلاً بالجميع")
        return
    try:
        conn = sqlite3.connect("wifi_store.db")
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT user_id FROM (SELECT user_id FROM users WHERE user_id IS NOT NULL UNION SELECT user_id FROM topups WHERE user_id IS NOT NULL)")
        rows = cur.fetchall()
        conn.close()
    except Exception as e:
        print("BTH_DB_ERR:", e, flush=True)
        bot.reply_to(message, f"خطأ في قراءة الأعضاء: {e}")
        return
    ok, fail = 0, 0
    st = bot.reply_to(message, f"جاري الإرسال إلى {len(rows)} عضو...")
    for (uid,) in rows:
        try:
            bot.send_message(uid, txt)
            ok += 1
        except Exception:
            fail += 1
    try:
        bot.edit_message_text(f"اكتمل الإرسال.\nنجح: {ok}\nفشل: {fail}", st.chat.id, st.message_id)
    except Exception:
        bot.reply_to(message, f"اكتمل الإرسال. نجح: {ok}، فشل: {fail}")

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



def _detect_network_from_text(text):
    if not isinstance(text, str):
        return None
    low = text.lower()
    if "غزة" in text or "gaza" in low:
        return "gaza"
    if "هلا" in text or "hala" in low:
        return "hala"
    return None

def _detect_category_from_text(text):
    if not isinstance(text, str):
        return None
    for cat in (5000, 2500, 1500, 1000, 500, 300, 200, 100):
        if str(cat) in text:
            return cat
    return None


USER_NET_CHOICE = {}

def _get_net_from_any(text):
    if not isinstance(text, str):
        return None
    low = text.lower()
    if "غزة" in text or "gaza" in low:
        return "gaza"
    if "هلا" in text or "hala" in low:
        return "hala"
    return None

def _get_cat_from_any(text):
    if not isinstance(text, str):
        return None
    for cat in (5000, 2500, 1500, 1000, 500, 300, 200, 100):
        if f"فئة {cat}" in text or f"_{cat}" in text or f":{cat}" in text or f" {cat} " in f" {text} ":
            return cat
    return None

def _count_available_cards(net, cat):
    conn = sqlite3.connect("wifi_store.db")
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM cards WHERE network = ? AND category = ? AND is_sold = 0",
        (net, cat)
    )
    cnt = cur.fetchone()[0]
    conn.close()
    return cnt

@bot.callback_query_handler(func=lambda c: isinstance(c.data, str) and ("gaza" in c.data.lower() or "hala" in c.data.lower() or "غزة" in c.data or "هلا" in c.data))
def cb_select_network_menu(call):
    data = call.data or ""
    net = _get_net_from_any(data)
    if not net:
        return
    cat_in_data = _get_cat_from_any(data)
    uid = call.from_user.id
    USER_NET_CHOICE[uid] = net
    net_ar = "غزة نت" if net == "gaza" else "هلا نت"

    # إذا ضغط على فئة للشراء
    if cat_in_data and ("buy" in data.lower() or "cat" in data.lower() or "pay" in data.lower() or data.endswith(f"_{cat_in_data}")):
        cat = cat_in_data
        try:
            conn = sqlite3.connect("wifi_store.db")
            cur = conn.cursor()
            cur.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?, 0)", (uid,))
            cur.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
            row_bal = cur.fetchone()
            bal = row_bal[0] if row_bal else 0

            if bal < cat:
                conn.rollback()
                conn.close()
                bot.answer_callback_query(call.id, f"رصيدك غير كافٍ ({bal} ريال). المطلوب: {cat} ريال", show_alert=True)
                return

            cur.execute(
                "SELECT id, card_code FROM cards WHERE network = ? AND category = ? AND is_sold = 0 ORDER BY id ASC LIMIT 1",
                (net, cat)
            )
            card_row = cur.fetchone()
            if not card_row:
                conn.rollback()
                conn.close()
                bot.answer_callback_query(call.id, f"لا توجد كروت متوفرة حالياً في {net_ar} فئة {cat}", show_alert=True)
                return

            card_id, card_code = card_row
            cur.execute("UPDATE users SET balance = balance - ? WHERE user_id = ? AND balance >= ?", (cat, uid, cat))
            if cur.rowcount == 0:
                conn.rollback()
                conn.close()
                bot.answer_callback_query(call.id, "تعذر خصم الرصيد، حاول مرة أخرى", show_alert=True)
                return

            cur.execute("UPDATE cards SET is_sold = 1 WHERE id = ? AND is_sold = 0", (card_id,))
            if cur.rowcount == 0:
                conn.rollback()
                conn.close()
                bot.answer_callback_query(call.id, "تم بيع الكرت للتو، حاول مرة أخرى", show_alert=True)
                return

            conn.commit()
            cur.execute("SELECT balance FROM users WHERE user_id = ?", (uid,))
            new_bal = cur.fetchone()[0]
            conn.close()

            bot.answer_callback_query(call.id, "تم الشراء بنجاح")
            bot.send_message(
                uid,
                f"تم شراء كرت ({net_ar}) - فئة {cat}:\n`{card_code}`\nرصيدك المتبقي: {new_bal} ريال",
                parse_mode="Markdown"
            )
            return
        except Exception as e:
            try:
                bot.answer_callback_query(call.id, "حدث خطأ أثناء الشراء", show_alert=True)
            except Exception:
                pass
            print("BUY_ERR:", e, flush=True)
            return

    # عرض قائمة الفئات المحدّثة بعدد المتوفر الحقيقي للشبكة المختارة
    try:
        from telebot import types
        kb = types.InlineKeyboardMarkup(row_width=2)
        cats = [100, 200, 300, 500, 1000, 1500, 2500, 5000]
        btns = []
        for c_val in cats:
            avail = _count_available_cards(net, c_val)
            btns.append(
                types.InlineKeyboardButton(
                    text=f"فئة {c_val} ريال (متوفر: {avail})",
                    callback_data=f"buy_{net}_{c_val}"
                )
            )
        for i in range(0, len(btns), 2):
            kb.row(*btns[i:i+2])
        bot.edit_message_text(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            text=f"شبكة: {net_ar}\nاختر الفئة المطلوبة:",
            reply_markup=kb
        )
        bot.answer_callback_query(call.id)
    except Exception as e:
        print("MENU_ERR:", e, flush=True)

@bot.callback_query_handler(func=lambda c: isinstance(c.data, str) and ("buy" in c.data.lower() or "card" in c.data.lower() or "gaza" in c.data.lower() or "hala" in c.data.lower()))
def cb_buy_separated_network(call):
    data = call.data or ""
    msg_txt = getattr(call.message, "text", "") or ""
    net = _detect_network_from_text(data) or _detect_network_from_text(msg_txt)
    cat = _detect_category_from_text(data) or _detect_category_from_text(msg_txt)
    if not net or not cat:
        return
    uid = call.from_user.id
    try:
        conn = sqlite3.connect("wifi_store.db")
        cur = conn.cursor()
        cur.execute(
            "SELECT id, card_code FROM cards WHERE network = ? AND category = ? AND is_sold = 0 ORDER BY id ASC LIMIT 1",
            (net, cat)
        )
        row = cur.fetchone()
        if not row:
            conn.close()
            bot.answer_callback_query(call.id, "الكروت نفدت لهذه الشبكة والفئة", show_alert=True)
            return
        card_id, card_code = row
        cur.execute("UPDATE cards SET is_sold = 1 WHERE id = ? AND is_sold = 0", (card_id,))
        if cur.rowcount == 0:
            conn.rollback()
            conn.close()
            bot.answer_callback_query(call.id, "تم بيع الكرت للتو، جرّب مرة أخرى", show_alert=True)
            return
        conn.commit()
        conn.close()
        net_label = "غزة نت" if net == "gaza" else "هلا نت"
        bot.answer_callback_query(call.id, "تم صرف الكرت")
        bot.send_message(uid, f"تم شراء كرت ({net_label}) - فئة {cat}:\n`{card_code}`", parse_mode="Markdown")
    except Exception as e:
        try:
            bot.answer_callback_query(call.id, "حدث خطأ أثناء الشراء", show_alert=True)
        except Exception:
            pass
        print("BUY_NET_ERR:", e, flush=True)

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

admin_states = {}

def admin_panel_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(
        types.KeyboardButton("➕ شحن كروت يدوي"),
        types.KeyboardButton("📢 رسالة جماعية"),
    )
    kb.add(
        types.KeyboardButton("📦 المخزون الحالي"),
        types.KeyboardButton("⬅️ القائمة الرئيسية"),
    )
    return kb

@bot.message_handler(func=lambda m: m.text == "🎛 لوحة التحكم" and m.from_user.id == ADMIN_ID)
def open_admin_panel(message):
    admin_states.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id,
        "🎛 <b>لوحة التحكم:</b>\nاختر العملية المطلوبة:",
        parse_mode="HTML",
        reply_markup=admin_panel_kb(),
    )

@bot.message_handler(func=lambda m: m.text == "➕ شحن كروت يدوي" and m.from_user.id == ADMIN_ID)
def choose_net_for_cards(message):
    kb = types.InlineKeyboardMarkup(row_width=2)
    buttons = [
        types.InlineKeyboardButton(net_name, callback_data=f"adm_net:{net_key}")
        for net_key, net_name in NETWORKS.items()
    ]
    kb.add(*buttons)
    bot.send_message(
        message.chat.id,
        "اختر الشبكة التي تريد شحن كروتها لحالها:",
        reply_markup=kb,
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_net:") and call.from_user.id == ADMIN_ID)
def choose_cat_for_cards(call):
    net_key = call.data.split(":", 1)[1]
    net_name = NETWORKS.get(net_key, net_key)
    cats = NETWORK_PRICES.get(net_key, [])
    kb = types.InlineKeyboardMarkup(row_width=3)
    buttons = [
        types.InlineKeyboardButton(str(cat), callback_data=f"adm_cat:{net_key}:{cat}")
        for cat in cats
    ]
    kb.add(*buttons)
    bot.answer_callback_query(call.id)
    bot.edit_message_text(
        f"اختر الفئة لشبكة <b>{net_name}</b>:",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="HTML",
        reply_markup=kb,
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith("adm_cat:") and call.from_user.id == ADMIN_ID)
def ask_cards_codes(call):
    _, net_key, cat_str = call.data.split(":", 2)
    net_name = NETWORKS.get(net_key, net_key)
    admin_states[call.from_user.id] = {
        "action": "add_cards",
        "network": net_key,
        "category": int(cat_str),
    }
    bot.answer_callback_query(call.id)
    bot.send_message(
        call.from_user.id,
        f"أرسل أكواد كروت <b>{net_name}</b> — فئة <b>{cat_str}</b> (كل كود في سطر مستقل):",
        parse_mode="HTML",
    )

@bot.message_handler(func=lambda m: m.text == "📢 رسالة جماعية" and m.from_user.id == ADMIN_ID)
def ask_broadcast_msg(message):
    admin_states[message.from_user.id] = {"action": "broadcast"}
    bot.send_message(
        message.chat.id,
        "📢 اكتب الرسالة التي تريد إرسالها لكل الأعضاء في البوت:",
    )

@bot.message_handler(func=lambda m: m.text == "📦 المخزون الحالي" and m.from_user.id == ADMIN_ID)
def show_admin_stock(message):
    conn, cursor = get_db()
    txt = "📦 <b>المخزون الحالي:</b>\n"
    for nk, nn in NETWORKS.items():
        txt += f"\n📡 <b>{nn}</b>:\n"
        for cat in NETWORK_PRICES.get(nk, []):
            cursor.execute(
                "SELECT COUNT(*) FROM cards WHERE network=? AND category=? AND is_sold=0",
                (nk, cat),
            )
            count = cursor.fetchone()[0]
            txt += f"• فئة {cat}: <b>{count}</b>\n"
    conn.close()
    bot.send_message(message.chat.id, txt, parse_mode="HTML")

@bot.message_handler(func=lambda m: m.from_user.id in admin_states)
def handle_admin_actions(message):
    uid = message.from_user.id
    if uid != ADMIN_ID:
        return
    state = admin_states.get(uid)
    if not state:
        return

    if message.text and message.text.startswith("/"):
        admin_states.pop(uid, None)
        return

    action = state.get("action")

    if action == "add_cards":
        codes = [line.strip() for line in (message.text or "").splitlines() if line.strip()]
        if not codes:
            bot.send_message(message.chat.id, "لم أجد أكواداً صالحة. أرسل كوداً واحداً على الأقل.")
            return

        net_key = state["network"]
        cat_val = state["category"]
        net_name = NETWORKS.get(net_key, net_key)

        conn, cursor = get_db()
        for code in codes:
            cursor.execute(
                "INSERT INTO cards (network, category, card_code, is_sold) VALUES (?, ?, ?, 0)",
                (net_key, cat_val, code),
            )
        conn.commit()
        conn.close()

        admin_states.pop(uid, None)
        bot.send_message(
            message.chat.id,
            f"✅ تمت إضافة <b>{len(codes)}</b> كرت إلى <b>{net_name}</b> — فئة <b>{cat_val}</b>.",
            parse_mode="HTML",
        )

    elif action == "broadcast":
        broadcast_text = message.text
        admin_states.pop(uid, None)

        conn, cursor = get_db()
        cursor.execute("SELECT user_id FROM users")
        rows = cursor.fetchall()
        conn.close()

        user_ids = [r[0] for r in rows if r and r[0] is not None]
        if not user_ids:
            bot.send_message(message.chat.id, "لا يوجد أعضاء في جدول users.")
            return

        status_msg = bot.send_message(
            message.chat.id,
            f"⏳ جاري إرسال الرسالة إلى <b>{len(user_ids)}</b> عضو...",
            parse_mode="HTML",
        )

        sent = 0
        failed = 0
        for target_uid in user_ids:
            try:
                bot.send_message(target_uid, broadcast_text, parse_mode="HTML")
                sent += 1
            except Exception:
                failed += 1

        bot.edit_message_text(
            f"✅ اكتمل الإرسال الجماعي:\n"
            f"• وصلت إلى: <b>{sent}</b>\n"
            f"• تعذّر وصولها إلى: <b>{failed}</b>",
            chat_id=message.chat.id,
            message_id=status_msg.message_id,
            parse_mode="HTML",
        )


def _attach_admin_btn(markup, uid):
    try:
        if uid == ADMIN_ID and markup is not None:
            for row in getattr(markup, "keyboard", []):
                for btn in row:
                    if getattr(btn, "text", "") == "🎛 لوحة التحكم":
                        return markup
            markup.add(types.KeyboardButton("🎛 لوحة التحكم"))
    except Exception:
        pass
    return markup

_orig_send_message = bot.send_message
def _patched_send_message(chat_id, text, *args, **kwargs):
    rm = kwargs.get("reply_markup")
    if isinstance(rm, types.ReplyKeyboardMarkup):
        _attach_admin_btn(rm, chat_id)
    return _orig_send_message(chat_id, text, *args, **kwargs)
bot.send_message = _patched_send_message


@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("إرسال للكل"))
def cmd_ar_broadcast(message):
    if getattr(message.from_user, "id", None) != ADMIN_ID:
        return
    msg_text = message.text.replace("إرسال للكل", "", 1).strip()
    if not msg_text:
        bot.reply_to(message, "اكتب الرسالة بعد عبارة: إرسال للكل\nمثال:\nإرسال للكل تم توفير كروت جديدة")
        return
    try:
        conn = sqlite3.connect("wifi_store.db")
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT user_id FROM (SELECT user_id FROM users WHERE user_id IS NOT NULL UNION SELECT user_id FROM topups WHERE user_id IS NOT NULL)")
        rows = cur.fetchall()
        conn.close()
    except Exception as e:
        bot.reply_to(message, f"خطأ في قاعدة البيانات: {e}")
        return
    ok, fail = 0, 0
    st = bot.reply_to(message, f"جاري الإرسال إلى {len(rows)} عضو...")
    for (uid,) in rows:
        try:
            bot.send_message(uid, msg_text)
            ok += 1
        except Exception:
            fail += 1
    try:
        bot.edit_message_text(f"تم الإرسال.\nنجح: {ok}\nفشل: {fail}", st.chat.id, st.message_id)
    except Exception:
        bot.reply_to(message, f"تم الإرسال. نجح: {ok}، فشل: {fail}")


@bot.message_handler(func=lambda m: isinstance(m.text, str) and m.text.startswith("بث:") and getattr(m.from_user, "id", None) == 1638687860)
def cmd_owner_bth(message):
    txt = message.text.split("بث:", 1)[1].strip()
    if not txt:
        bot.reply_to(message, "اكتب الرسالة بعد بث:\nمثال:\nبث: أهلاً بالجميع")
        return
    try:
        conn = sqlite3.connect("wifi_store.db")
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT user_id FROM (SELECT user_id FROM users WHERE user_id IS NOT NULL UNION SELECT user_id FROM topups WHERE user_id IS NOT NULL)")
        rows = cur.fetchall()
        conn.close()
    except Exception as e:
        bot.reply_to(message, f"خطأ في قراءة الأعضاء: {e}")
        return
    ok, fail = 0, 0
    st = bot.reply_to(message, f"جاري الإرسال إلى {len(rows)} عضو...")
    for (uid,) in rows:
        try:
            bot.send_message(uid, txt)
            ok += 1
        except Exception:
            fail += 1
    try:
        bot.edit_message_text(f"اكتمل الإرسال.\nنجح: {ok}\nفشل: {fail}", st.chat.id, st.message_id)
    except Exception:
        bot.reply_to(message, f"اكتمل الإرسال. نجح: {ok}، فشل: {fail}")
