import os
import re
import sqlite3
import logging
from datetime import datetime

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_IDS = {1638687860}
DB = os.getenv("DB_PATH", "gaza_net.db")
CATEGORIES = [100, 200, 300, 500, 1000, 1500, 2500, 5000]

PAYMENTS = {
    "basiri": (
        "🏦 بنك البسيري ✨\n"
        "👤 الاسم: زيد حسن سالم الكلالي\n"
        "🔢 رقم الحساب: 231034574"
    ),
    "karimi": (
        "🏦 بنك الكريمي ✨\n"
        "👤 الاسم: زيد حسن سالم الكلالي\n"
        "🔢 رقم الحساب: 3156288453\n"
        "💱 العملة: ريال يمني"
    ),
    "unified": (
        "📲 الشبكة الموحدة ⚡\n"
        "👤 الاسم: زيد حسن سالم الكلالي\n"
        "📱 رقم الجوال: 781442392\n"
        "📩 أرسل رقم الحوالة بعد التحويل."
    )
}

logging.basicConfig(level=logging.INFO)

def connect():
    con = sqlite3.connect(DB, timeout=30)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, balance INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS cards (id INTEGER PRIMARY KEY AUTOINCREMENT, category INTEGER, code TEXT, sold INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS topups (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount INTEGER, method TEXT, reference TEXT, status TEXT DEFAULT 'pending');
        CREATE TABLE IF NOT EXISTS purchases (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, category INTEGER, card_id INTEGER, date TEXT);
        """)

def register_user(user):
    if user:
        with connect() as con:
            con.execute("INSERT OR IGNORE INTO users(id, name, balance) VALUES(?, ?, 0)", (user.id, user.full_name or ""))

def is_admin(user_id):
    return user_id in ADMIN_IDS

def main_menu(admin=False):
    buttons = [
        [InlineKeyboardButton("🛒 شراء الكروت", callback_data="buy"), InlineKeyboardButton("💳 شحن الرصيد", callback_data="charge")],
        [InlineKeyboardButton("👛 رصيدي", callback_data="balance"), InlineKeyboardButton("📦 طلباتي", callback_data="orders")],
        [InlineKeyboardButton("☎️ الدعم الفني", callback_data="support")]
    ]
    if admin:
        buttons.append([InlineKeyboardButton("⚙️ لوحة الإدارة", callback_data="admin")])
    return InlineKeyboardMarkup(buttons)

def admin_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ إضافة كرت", callback_data="add_card"), InlineKeyboardButton("📦 المخزون", callback_data="stock")],
        [InlineKeyboardButton("💰 طلبات الشحن", callback_data="requests"), InlineKeyboardButton("👥 تعديل رصيد", callback_data="edit_balance")],
        [InlineKeyboardButton("📊 الإحصائيات", callback_data="stats"), InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    register_user(update.effective_user)
    await update.message.reply_text(
        "🌐 أهلاً بك في متجر غزة نت ✨\n\n"
        "🚀 احصل على كروت الإنترنت بسرعة وأمان.\n"
        "👇 اختر الخدمة المطلوبة:",
        reply_markup=main_menu(is_admin(update.effective_user.id))
    )

async def buy_cards(query):
    with connect() as con:
        rows = con.execute("SELECT category, COUNT(*) AS total FROM cards WHERE sold=0 GROUP BY category").fetchall()
    avail = {r["category"]: r["total"] for r in rows}
    buttons = [[InlineKeyboardButton(f"🎫 {c:,} ريال ({avail.get(c, 0)})", callback_data=f"buy_{c}")] for c in CATEGORIES]
    buttons.append([InlineKeyboardButton("↩️ رجوع", callback_data="home")])
    await query.edit_message_text("🛒 اختر فئة الكرت المطلوبة:", reply_markup=InlineKeyboardMarkup(buttons))

async def purchase(query, user_id, category):
    with connect() as con:
        try:
            con.execute("BEGIN IMMEDIATE")
            con.execute("INSERT OR IGNORE INTO users(id, balance) VALUES(?, 0)", (user_id,))
            user = con.execute("SELECT balance FROM users WHERE id=?", (user_id,)).fetchone()
            if not user or user["balance"] < category:
                con.rollback()
                return await query.edit_message_text("❌ رصيدك غير كافٍ لإتمام الشراء.", reply_markup=main_menu(is_admin(user_id)))
            card = con.execute("SELECT id, code FROM cards WHERE category=? AND sold=0 ORDER BY id ASC LIMIT 1", (category,)).fetchone()
            if not card:
                con.rollback()
                return await query.edit_message_text("⚠️ نفدت الكروت من هذه الفئة حالياً.", reply_markup=main_menu(is_admin(user_id)))
            if con.execute("UPDATE cards SET sold=1 WHERE id=? AND sold=0", (card["id"],)).rowcount == 0 or con.execute("UPDATE users SET balance=balance-? WHERE id=? AND balance>=?", (category, user_id, category)).rowcount == 0:
                con.rollback()
                return await query.edit_message_text("⚠️ تعذر إتمام الشراء، حاول مرة أخرى.", reply_markup=main_menu(is_admin(user_id)))
            con.execute("INSERT INTO purchases(user_id, category, card_id, date) VALUES(?, ?, ?, ?)", (user_id, category, card["id"], datetime.now().isoformat()))
            con.commit()
        except Exception:
            con.rollback()
            logging.exception("Purchase error")
            return await query.edit_message_text("⚠️ حدث خطأ أثناء الشراء، حاول مرة أخرى.")
    await query.edit_message_text(
        f"✅ تمت عملية الشراء بنجاح 🎉\n\n"
        f"🎫 الفئة: {category:,} ريال\n"
        f"🔐 كود الكرت:\n`{card['code']}`",
        parse_mode="Markdown",
        reply_markup=main_menu(is_admin(user_id))
    )

async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    uid = query.from_user.id
    data = query.data
    register_user(query.from_user)

    if data == "home":
        context.user_data.clear()
        await query.edit_message_text("🌐 متجر غزة نت ✨\n👇 اختر الخدمة المطلوبة:", reply_markup=main_menu(is_admin(uid)))
    elif data == "buy":
        await buy_cards(query)
    elif data.startswith("buy_"):
        await purchase(query, uid, int(data.split("_")[1]))
    elif data == "charge":
        await query.edit_message_text("💳 اختر طريقة شحن الرصيد:", reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("🏦 البسيري", callback_data="pay_basiri")],
            [InlineKeyboardButton("🏦 الكريمي", callback_data="pay_karimi")],
            [InlineKeyboardButton("📲 الشبكة الموحدة", callback_data="pay_unified")],
            [InlineKeyboardButton("↩️ رجوع", callback_data="home")]
        ]))
    elif data.startswith("pay_"):
        method = data.replace("pay_", "")
        if method not in PAYMENTS:
            return await query.edit_message_text("⚠️ طريقة الدفع هذه غير متاحة.", reply_markup=main_menu(is_admin(uid)))
        context.user_data["topup_method"] = method
        context.user_data["step"] = "amount"
        await query.edit_message_text(PAYMENTS[method] + "\n\n💵 أرسل مبلغ الشحن بالريال اليمني.")
    elif data == "balance":
        with connect() as con:
            row = con.execute("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()
        await query.edit_message_text(f"👛 رصيدك الحالي: {(row['balance'] if row else 0):,} ريال", reply_markup=main_menu(is_admin(uid)))
    elif data == "orders":
        with connect() as con:
            rows = con.execute("SELECT category FROM purchases WHERE user_id=? ORDER BY id DESC LIMIT 10", (uid,)).fetchall()
        msg = "📦 مشترياتك الأخيرة:\n\n" + "\n".join(f"🎫 {r['category']:,} ريال" for r in rows) if rows else "📭 لا توجد مشتريات حتى الآن."
        await query.edit_message_text(msg, reply_markup=main_menu(is_admin(uid)))
    elif data == "support":
        await query.edit_message_text("☎️ للدعم الفني تواصل مع إدارة غزة نت ✨", reply_markup=main_menu(is_admin(uid)))
    elif data == "admin":
        if not is_admin(uid):
            return await query.edit_message_text("⛔ غير مصرح لك.")
        await query.edit_message_text("⚙️ لوحة إدارة غزة نت", reply_markup=admin_menu())
    elif not is_admin(uid):
        await query.edit_message_text("⛔ ليس لديك صلاحية.")
    elif data == "add_card":
        await query.edit_message_text("🎫 اختر فئة الكرت:", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(f"{c:,} ريال", callback_data=f"category_{c}")] for c in CATEGORIES]))
    elif data.startswith("category_"):
        context.user_data["category"] = int(data.split("_")[1])
        context.user_data["step"] = "card_code"
        await query.edit_message_text(f"✍️ أرسل كود الكرت أو عدة أكواد (كل كود في سطر) لفئة {context.user_data['category']:,} ريال.")
    elif data == "stock":
        with connect() as con:
            rows = con.execute("SELECT category, COUNT(*) AS total FROM cards WHERE sold=0 GROUP BY category").fetchall()
        stock = {r["category"]: r["total"] for r in rows}
        msg = "📦 المخزون المتاح:\n\n" + "\n".join(f"• {c:,} ريال: {stock.get(c, 0)} كرت" for c in CATEGORIES)
        await query.edit_message_text(msg, reply_markup=admin_menu())
    elif data == "requests":
        with connect() as con:
            rows = con.execute("SELECT * FROM topups WHERE status='pending'").fetchall()
        if not rows:
            return await query.edit_message_text("📭 لا توجد طلبات معلقة.", reply_markup=admin_menu())
        for r in rows:
            await query.message.reply_text(
                f"🧾 طلب شحن #{r['id']}\n👤 المستخدم: {r['user_id']}\n💵 المبلغ: {r['amount']:,} ريال\n💳 الطريقة: {r['method']}\n🔢 رقم الحوالة: {r['reference']}",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ قبول", callback_data=f"approve_{r['id']}"), InlineKeyboardButton("❌ رفض", callback_data=f"reject_{r['id']}")]])
            )
        await query.edit_message_text("📋 طلبات الشحن أعلاه.", reply_markup=admin_menu())
    elif data.startswith("approve_") or data.startswith("reject_"):
        topup_id = int(data.split("_")[1])
        approve = data.startswith("approve_")
        with connect() as con:
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT * FROM topups WHERE id=? AND status='pending'", (topup_id,)).fetchone()
            if not row:
                con.rollback()
                return await query.edit_message_text("⚠️ تمت مراجعة الطلب مسبقاً.")
            con.execute("UPDATE topups SET status=? WHERE id=?", ("approved" if approve else "rejected", topup_id))
            if approve:
                con.execute("INSERT OR IGNORE INTO users(id, balance) VALUES(?, 0)", (row["user_id"],))
                con.execute("UPDATE users SET balance=balance+? WHERE id=?", (row["amount"], row["user_id"]))
            con.commit()
        await context.bot.send_message(row["user_id"], "✅ تم قبول شحن رصيدك وإضافته إلى حسابك 🎉" if approve else "❌ تم رفض طلب الشحن. تواصل مع الإدارة.")
        await query.edit_message_text("✅ تمت مراجعة طلب الشحن بنجاح.", reply_markup=admin_menu())
    elif data == "edit_balance":
        context.user_data["step"] = "admin_balance"
        await query.edit_message_text("👥 أرسل رقم المستخدم والمبلغ بهذا الشكل:\n123456789 500\n\n➖ للخصم أرسل مبلغاً سالباً.")
    elif data == "stats":
        with connect() as con:
            users = con.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
            sold = con.execute("SELECT COUNT(*) AS n FROM cards WHERE sold=1").fetchone()["n"]
        await query.edit_message_text(f"📊 إحصائيات غزة نت\n\n👥 المستخدمون: {users}\n🎫 الكروت المباعة: {sold}", reply_markup=admin_menu())

async def messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = (update.message.text or "").strip()
    step = context.user_data.get("step")
    register_user(update.effective_user)

    if step == "amount":
        try:
            amount = int(text.replace(",", ""))
            if amount <= 0:
                raise ValueError
        except ValueError:
            return await update.message.reply_text("⚠️ أرسل مبلغاً صحيحاً.")
        context.user_data["amount"] = amount
        context.user_data["step"] = "reference"
        return await update.message.reply_text("🔢 أرسل رقم الحوالة بعد التحويل.")
    elif step == "reference":
        amount = context.user_data.pop("amount")
        method = context.user_data.pop("topup_method")
        context.user_data.pop("step", None)
        with connect() as con:
            req_id = con.execute("INSERT INTO topups(user_id, amount, method, reference) VALUES(?, ?, ?, ?)", (uid, amount, method, text)).lastrowid
            con.commit()
        await update.message.reply_text(f"✅ تم إرسال طلب الشحن رقم #{req_id}.\n⏳ سيتم التحقق من الحوالة قبل إضافة الرصيد.")
        for admin_id in ADMIN_IDS:
            await context.bot.send_message(
                admin_id,
                f"🔔 طلب شحن جديد #{req_id}\n👤 المستخدم: {uid}\n💵 المبلغ: {amount:,} ريال\n💳 الطريقة: {method}\n🔢 رقم الحوالة: {text}",
                reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ قبول", callback_data=f"approve_{req_id}"), InlineKeyboardButton("❌ رفض", callback_data=f"reject_{req_id}")]])
            )
    elif step == "card_code" and is_admin(uid):
        category = context.user_data.pop("category")
        context.user_data.pop("step", None)
        codes = [c.strip() for c in re.split(r"[\n,]+", text) if c.strip()]
        if not codes:
            return await update.message.reply_text("⚠️ أرسل كوداً صحيحاً واحداً على الأقل.", reply_markup=admin_menu())
        with connect() as con:
            for c in codes:
                con.execute("INSERT INTO cards(category, code, sold) VALUES(?, ?, 0)", (category, c))
            con.commit()
        await update.message.reply_text(f"✅ تمت إضافة {len(codes)} كرت بنجاح 🎉\n🎫 الفئة: {category:,} ريال", reply_markup=admin_menu())
    elif step == "admin_balance" and is_admin(uid):
        try:
            target, amount = map(int, text.split())
            if amount == 0:
                raise ValueError
        except ValueError:
            return await update.message.reply_text("⚠️ الصيغة الصحيحة:\n123456789 500")
        context.user_data.pop("step", None)
        with connect() as con:
            con.execute("INSERT OR IGNORE INTO users(id, balance) VALUES(?, 0)", (target,))
            con.execute("UPDATE users SET balance=balance+? WHERE id=?", (amount, target))
            con.commit()
        await update.message.reply_text("✅ تم تعديل رصيد المستخدم بنجاح.", reply_markup=admin_menu())

def main():
    if not TOKEN:
        raise RuntimeError("ضع BOT_TOKEN في متغيرات Railway.")
    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, messages))
    print("Gaza Net Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
