import sqlite3
import logging
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

def init_db():
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            category TEXT,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💰 *Expense Tracker Bot*\n\n"
        "Commands:\n"
        "/add `<amount> <category>` — Add expense\n"
        "/list — Show recent expenses\n"
        "/total — Show total spent\n"
        "/month — Show this month's expenses\n"
        "/today — Show today's expenses\n"
        "/delete `<id>` — Delete an expense\n"
        "/help — Show this help\n\n"
        "Example: `/add 12.50 coffee`",
        parse_mode='Markdown'
    )

async def add_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "❌ Usage: `/add <amount> <category>`\n"
            "Example: `/add 25.00 groceries`",
            parse_mode='Markdown'
        )
        return
    
    try:
        amount = float(context.args[0])
        category = ' '.join(context.args[1:]).lower()
    except ValueError:
        await update.message.reply_text("❌ Amount must be a number. Example: `/add 10.50 food`")
        return
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute(
        "INSERT INTO expenses (user_id, amount, category) VALUES (?, ?, ?)",
        (user_id, amount, category)
    )
    conn.commit()
    expense_id = c.lastrowid
    conn.close()
    
    await update.message.reply_text(
        f"✅ Added: *${amount:.2f}* for *{category.capitalize()}*\n"
        f"ID: `{expense_id}`",
        parse_mode='Markdown'
    )

async def list_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute(
        "SELECT id, amount, category, date FROM expenses WHERE user_id = ? ORDER BY date DESC LIMIT 10",
        (user_id,)
    )
    rows = c.fetchall()
    conn.close()
    
    if not rows:
        await update.message.reply_text("📭 No expenses yet. Use `/add` to start tracking!")
        return
    
    msg = "📋 *Your Recent Expenses:*\n\n"
    for row in rows:
        msg += f"`#{row[0]}` | ${row[1]:.2f} | {row[2].capitalize()} | {row[3][:10]}\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown')

async def total_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    
    c.execute("SELECT SUM(amount) FROM expenses WHERE user_id = ?", (user_id,))
    total = c.fetchone()[0] or 0
    
    c.execute(
        "SELECT category, SUM(amount) FROM expenses WHERE user_id = ? GROUP BY category ORDER BY SUM(amount) DESC",
        (user_id,)
    )
    categories = c.fetchall()
    conn.close()
    
    msg = f"💸 *Total Spent:* ${total:.2f}\n\n*By Category:*\n"
    for cat, amt in categories:
        msg += f"• {cat.capitalize()}: ${amt:.2f}\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown')
async def month_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    now = datetime.now()
    year_month = now.strftime("%Y-%m")
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute(
        "SELECT id, amount, category, date FROM expenses WHERE user_id = ? AND date LIKE ? ORDER BY date DESC",
        (user_id, f"{year_month}%")
    )
    rows = c.fetchall()
    
    c.execute("SELECT SUM(amount) FROM expenses WHERE user_id = ? AND date LIKE ?", (user_id, f"{year_month}%"))
    total = c.fetchone()[0] or 0
    conn.close()
    
    if not rows:
        await update.message.reply_text(f"📭 No expenses for {now.strftime('%B %Y')} yet.")
        return
    
    msg = f"📅 *Expenses for {now.strftime('%B %Y')}:*\n*Total: ${total:.2f}*\n\n"
    for row in rows:
        msg += f"`#{row[0]}` | ${row[1]:.2f} | {row[2].capitalize()} | {row[3][:10]}\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown')
    
async def delete_expense(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if len(context.args) != 1:
        await update.message.reply_text("❌ Usage: `/delete <id>`\nGet the ID from `/list`")
        return
    
    try:
        expense_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ ID must be a number.")
        return
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute(
        "DELETE FROM expenses WHERE id = ? AND user_id = ?",
        (expense_id, user_id)
    )
    conn.commit()
    deleted = c.rowcount
    conn.close()
    
    if deleted > 0:
        await update.message.reply_text(f"🗑️ Deleted expense #{expense_id}")
    else:
        await update.message.reply_text("❌ Expense not found or you don't own it.")

async def month_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    now = datetime.now()
    year_month = now.strftime("%Y-%m")
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute(
        "SELECT id, amount, category, date FROM expenses WHERE user_id = ? AND date LIKE ? ORDER BY date DESC",
        (user_id, f"{year_month}%")
    )
    rows = c.fetchall()
    
    c.execute("SELECT SUM(amount) FROM expenses WHERE user_id = ? AND date LIKE ?", (user_id, f"{year_month}%"))
    total = c.fetchone()[0] or 0
    conn.close()
    
    if not rows:
        await update.message.reply_text(f"📭 No expenses for {now.strftime('%B %Y')} yet.")
        return
    
    msg = f"📅 *Expenses for {now.strftime('%B %Y')}:*\n*Total: ${total:.2f}*\n\n"
    for row in rows:
        msg += f"`#{row[0]}` | ${row[1]:.2f} | {row[2].capitalize()} | {row[3][:10]}\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown')

async def today_expenses(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    today = datetime.now().strftime("%Y-%m-%d")
    
    conn = sqlite3.connect('expenses.db')
    c = conn.cursor()
    c.execute(
        "SELECT id, amount, category FROM expenses WHERE user_id = ? AND date LIKE ? ORDER BY amount DESC",
        (user_id, f"{today}%")
    )
    rows = c.fetchall()
    
    c.execute("SELECT SUM(amount) FROM expenses WHERE user_id = ? AND date LIKE ?", (user_id, f"{today}%"))
    total = c.fetchone()[0] or 0
    conn.close()
    
    if not rows:
        await update.message.reply_text("📭 No expenses today.")
        return
    
    msg = f"📆 *Today's Expenses:*\n*Total: ${total:.2f}*\n\n"
    for row in rows:
        msg += f"`#{row[0]}` | ${row[1]:.2f} | {row[2].capitalize()}\n"
    
    await update.message.reply_text(msg, parse_mode='Markdown')

def main():
    TOKEN = "8793044379:AAEOYNOZoeMQOOjrPOh3igw0PPCsuhPqOEs"
    
    init_db()
    
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", start))
    app.add_handler(CommandHandler("add", add_expense))
    app.add_handler(CommandHandler("list", list_expenses))
    app.add_handler(CommandHandler("total", total_expenses))
    app.add_handler(CommandHandler("delete", delete_expense))
    app.add_handler(CommandHandler("month", month_expenses))
    app.add_handler(CommandHandler("today", today_expenses))
    
    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
