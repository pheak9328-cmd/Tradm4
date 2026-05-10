"""
╔══════════════════════════════════════════════════╗
║       MT4 Signal Telegram Bot — Python           ║
║   គ្រប់គ្រង Subscribers & បែងចែក Signal         ║
╚══════════════════════════════════════════════════╝
"""

import os
import json
import logging
import asyncio
from datetime import datetime
from pathlib import Path
from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup
)
from telegram.ext import (
    Application, CommandHandler,
    CallbackQueryHandler, ContextTypes,
)

# ══════════════════════════════════════════
#  Setup — Token មកពី Render Environment
# ══════════════════════════════════════════
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
ADMIN_ID  = int(os.environ.get("ADMIN_ID", "0"))
DATA_FILE = Path("subscribers.json")

logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ══════════════════════════════════════════
#  Data
# ══════════════════════════════════════════
def load_data() -> dict:
    if DATA_FILE.exists():
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    return {"subscribers": [], "signals_sent": 0}

def save_data(data: dict):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID

# ══════════════════════════════════════════
#  /start
# ══════════════════════════════════════════
async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    data = load_data()
    keyboard = [
        [InlineKeyboardButton("📡 Subscribe Signal", callback_data="subscribe")],
        [InlineKeyboardButton("📊 ស្ថានភាព Bot",     callback_data="status")],
        [InlineKeyboardButton("ℹ️ របៀបប្រើ",         callback_data="help")],
    ]
    await update.message.reply_text(
        f"🤖 *MT4 Signal Bot* ស្វាគមន៍!\n\n"
        f"👤 សួស្ដី *{user.first_name}*!\n"
        f"👥 Subscribers: *{len(data['subscribers'])}* នាក់\n"
        f"📨 Signals ផ្ញើហើយ: *{data['signals_sent']}*\n\n"
        f"💡 ចុច *Subscribe* ដើម្បីទទួល Signal MT4!",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

# ══════════════════════════════════════════
#  /subscribe & /unsubscribe
# ══════════════════════════════════════════
async def cmd_subscribe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    data = load_data()
    if user_id in data["subscribers"]:
        await update.message.reply_text("✅ អ្នកបានចុះឈ្មោះរួចហើយ!")
        return
    data["subscribers"].append(user_id)
    save_data(data)
    await update.message.reply_text(
        "🎉 *ចុះឈ្មោះជោគជ័យ!*\n\n"
        "📡 នឹងទទួល Signal MT4 ដោយស្វ័យប្រវត្តិ\n"
        "❌ ចង់ឈប់: /unsubscribe",
        parse_mode="Markdown",
    )

async def cmd_unsubscribe(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    data = load_data()
    if user_id not in data["subscribers"]:
        await update.message.reply_text("⚠️ អ្នកមិនទាន់ Subscribe!")
        return
    data["subscribers"].remove(user_id)
    save_data(data)
    await update.message.reply_text("✅ Unsubscribed!\n\n📡 ចុះឈ្មោះម្ដងទៀត: /subscribe")

# ══════════════════════════════════════════
#  /status
# ══════════════════════════════════════════
async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    data = load_data()
    await update.message.reply_text(
        f"📊 *Bot Status*\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"👥 Subscribers: `{len(data['subscribers'])}`\n"
        f"📨 Signals ផ្ញើ: `{data['signals_sent']}`\n"
        f"🟢 Status: `Online`\n"
        f"⏰ `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`\n"
        f"━━━━━━━━━━━━━━━━",
        parse_mode="Markdown",
    )

# ══════════════════════════════════════════
#  /broadcast — Admin
# ══════════════════════════════════════════
async def cmd_broadcast(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 Admin តែប៉ុណ្ណោះ!")
        return
    if not ctx.args:
        await update.message.reply_text(
            "📢 *របៀបប្រើ:*\n`/broadcast <message>`",
            parse_mode="Markdown",
        )
        return
    await broadcast_to_all(ctx.bot, " ".join(ctx.args))
    await update.message.reply_text("✅ ផ្ញើជោគជ័យ!")

# ══════════════════════════════════════════
#  /signal — Admin
# ══════════════════════════════════════════
async def cmd_signal(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 Admin តែប៉ុណ្ណោះ!")
        return
    if len(ctx.args) < 6:
        await update.message.reply_text(
            "📋 *Format:*\n`/signal BUY XAUUSD 2350.00 2340.00 2360.00 2380.00`",
            parse_mode="Markdown",
        )
        return
    direction, pair, price, sl, tp1, tp2 = ctx.args[:6]
    emoji  = "🟢" if direction.upper() == "BUY" else "🔴"
    action = "BUY  📈" if direction.upper() == "BUY" else "SELL 📉"
    msg = (
        f"{emoji} *SIGNAL: {action}*\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"💹 *Pair:* `{pair}`\n"
        f"💰 *Price:* `{price}`\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"🛡 *SL:* `{sl}`\n"
        f"🎯 *TP1:* `{tp1}`\n"
        f"🎯 *TP2:* `{tp2}`\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"#{pair} #{direction.upper()}"
    )
    await broadcast_to_all(ctx.bot, msg)
    await update.message.reply_text("✅ Signal ផ្ញើជោគជ័យ!")

# ══════════════════════════════════════════
#  /stats — Admin
# ══════════════════════════════════════════
async def cmd_stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("🚫 Admin តែប៉ុណ្ណោះ!")
        return
    data = load_data()
    sub_list = "\n".join([f"`{uid}`" for uid in data["subscribers"][:10]])
    more = "\n`...`" if len(data["subscribers"]) > 10 else ""
    await update.message.reply_text(
        f"📈 *Admin Stats*\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"👥 Subscribers: `{len(data['subscribers'])}`\n"
        f"📨 Signals Sent: `{data['signals_sent']}`\n"
        f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"🆔 IDs:\n{sub_list}{more}",
        parse_mode="Markdown",
    )

# ══════════════════════════════════════════
#  Broadcast
# ══════════════════════════════════════════
async def broadcast_to_all(bot, message: str):
    data = load_data()
    failed = []
    for uid in data["subscribers"]:
        try:
            await bot.send_message(chat_id=uid, text=message, parse_mode="Markdown")
            await asyncio.sleep(0.05)
        except Exception as e:
            logger.warning(f"Cannot send to {uid}: {e}")
            failed.append(uid)
    for uid in failed:
        data["subscribers"].remove(uid)
    data["signals_sent"] = data.get("signals_sent", 0) + 1
    save_data(data)

# ══════════════════════════════════════════
#  Callbacks
# ══════════════════════════════════════════
async def handle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = load_data()

    if query.data == "subscribe":
        uid = query.from_user.id
        if uid in data["subscribers"]:
            await query.edit_message_text("✅ អ្នកបានចុះឈ្មោះរួចហើយ!")
        else:
            data["subscribers"].append(uid)
            save_data(data)
            await query.edit_message_text(
                "🎉 *ចុះឈ្មោះជោគជ័យ!*\n📡 Signal MT4 នឹងចូលមកដោយស្វ័យប្រវត្តិ\n❌ ឈប់: /unsubscribe",
                parse_mode="Markdown"
            )
    elif query.data == "status":
        await query.edit_message_text(
            f"📊 *Bot Status*\n━━━━━━━━━━━━━━━━\n"
            f"👥 Subscribers: `{len(data['subscribers'])}`\n"
            f"📨 Signals: `{data['signals_sent']}`\n"
            f"🟢 Status: `Online`\n⏰ {datetime.now().strftime('%H:%M:%S')}\n━━━━━━━━━━━━━━━━",
            parse_mode="Markdown"
        )
    elif query.data == "help":
        await query.edit_message_text(
            "ℹ️ *Commands*\n━━━━━━━━━━━━━━━━\n"
            "🔔 /subscribe\n🔕 /unsubscribe\n📊 /status\n"
            "━━━━━━━━━━━━━━━━\n👑 *Admin:*\n"
            "📢 /broadcast\n📡 /signal\n📈 /stats",
            parse_mode="Markdown"
        )

# ══════════════════════════════════════════
#  Main
# ══════════════════════════════════════════
def main():
    if not BOT_TOKEN:
        print("❌ BOT_TOKEN មិនមាន! សូម Set ក្នុង Render → Environment")
        return

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",       cmd_start))
    app.add_handler(CommandHandler("subscribe",   cmd_subscribe))
    app.add_handler(CommandHandler("unsubscribe", cmd_unsubscribe))
    app.add_handler(CommandHandler("status",      cmd_status))
    app.add_handler(CommandHandler("broadcast",   cmd_broadcast))
    app.add_handler(CommandHandler("signal",      cmd_signal))
    app.add_handler(CommandHandler("stats",       cmd_stats))
    app.add_handler(CallbackQueryHandler(handle_callback))

    print("🤖 MT4 Signal Bot Online!")
    print(f"👑 Admin ID: {ADMIN_ID}")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
