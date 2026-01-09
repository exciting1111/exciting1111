import logging
import json
import os
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ConversationHandler,
    ContextTypes,
)

# 配置日志
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# 定义状态
AMOUNT, ACCOUNT, HASH, PHOTO = range(4)

# 配置文件路径
CONFIG_FILE = "bot_config.json"

# 默认配置信息 (请在部署时修改或通过 /setrate 命令更新)
DEFAULT_CONFIG = {
    "BOT_TOKEN": "YOUR_BOT_TOKEN_HERE",
    "ADMIN_CHAT_ID": "YOUR_ADMIN_CHAT_ID_HERE",
    "USDT_ADDRESS": "YOUR_USDT_RECEIVE_ADDRESS_HERE",
    "EXCHANGE_RATE": "7.0"  # 默认汇率
}

def load_config():
    """从本地文件加载配置"""
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return DEFAULT_CONFIG

def save_config(config):
    """保存配置到本地文件"""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)

# 加载初始配置
config = load_config()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """开始对话，发送汇率和收款地址"""
    current_rate = config.get("EXCHANGE_RATE", "未设置")
    usdt_addr = config.get("USDT_ADDRESS", "未设置")
    
    welcome_text = (
        f"👋 您好！欢迎使用汇率助手。\n\n"
        f"📊 **今日汇率**: 1 USDT = {current_rate} CNY\n"
        f"🏦 **USDT 接收地址 (TRC20)**:\n`{usdt_addr}`\n\n"
        "请选择或输入您要转账的 **USDT 金额**:"
    )
    
    reply_keyboard = [["100", "500", "1000"], ["其他金额"]]
    await update.message.reply_text(
        welcome_text,
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardMarkup(
            reply_keyboard, one_time_keyboard=True, resize_keyboard=True
        ),
    )
    return AMOUNT

async def set_rate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """管理员设置汇率命令: /setrate 7.15"""
    user_id = str(update.effective_user.id)
    admin_id = str(config.get("ADMIN_CHAT_ID"))
    
    if user_id != admin_id:
        await update.message.reply_text("❌ 抱歉，您没有权限执行此操作。")
        return

    if not context.args:
        await update.message.reply_text("❓ 请提供汇率数值。用法: `/setrate 7.15`", parse_mode="Markdown")
        return

    new_rate = context.args[0]
    config["EXCHANGE_RATE"] = new_rate
    save_config(config)
    
    await update.message.reply_text(f"✅ 汇率已成功更新为: **{new_rate}**", parse_mode="Markdown")

async def set_addr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """管理员设置收款地址命令: /setaddr Txxxx..."""
    user_id = str(update.effective_user.id)
    admin_id = str(config.get("ADMIN_CHAT_ID"))
    
    if user_id != admin_id:
        await update.message.reply_text("❌ 抱歉，您没有权限执行此操作。")
        return

    if not context.args:
        await update.message.reply_text("❓ 请提供新的 USDT 地址。用法: `/setaddr 您的地址`", parse_mode="Markdown")
        return

    new_addr = context.args[0]
    config["USDT_ADDRESS"] = new_addr
    save_config(config)
    
    await update.message.reply_text(f"✅ USDT 接收地址已更新为:\n`{new_addr}`", parse_mode="Markdown")

async def amount(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """保存金额，询问收款账号"""
    user_data = context.user_data
    user_data["amount"] = update.message.text
    await update.message.reply_text(
        f"✅ 已记录金额: {user_data['amount']} USDT\n\n"
        "请输入您的 **收款账号** (或其他必要信息):",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ACCOUNT

async def account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """保存收款账号，询问交易哈希"""
    user_data = context.user_data
    user_data["account"] = update.message.text
    await update.message.reply_text(
        "✅ 已记录收款账号。\n\n"
        "请在钱包完成转账后，发送 **交易哈希值 (TXID)**:"
    )
    return HASH

async def tx_hash(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """保存哈希值，询问截图"""
    user_data = context.user_data
    user_data["hash"] = update.message.text
    await update.message.reply_text(
        "✅ 已记录交易哈希。\n\n"
        "最后一步，请上传您的 **转账截图**:"
    )
    return PHOTO

async def photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """接收截图并转发所有信息给管理员"""
    user = update.message.from_user
    user_data = context.user_data
    admin_id = config.get("ADMIN_CHAT_ID")
    
    if not update.message.photo:
        await update.message.reply_text("❌ 请上传一张图片作为转账截图。")
        return PHOTO

    photo_file = await update.message.photo[-1].get_file()
    
    admin_msg = (
        f"🔔 **收到新订单**\n\n"
        f"👤 用户: {user.full_name} (@{user.username})\n"
        f"🆔 用户ID: {user.id}\n"
        f"💰 金额: {user_data['amount']} USDT\n"
        f"💳 收款账号: {user_data['account']}\n"
        f"🔗 交易哈希: `{user_data['hash']}`"
    )
    
    try:
        await context.bot.send_photo(
            chat_id=admin_id,
            photo=photo_file.file_id,
            caption=admin_msg,
            parse_mode="Markdown"
        )
        await update.message.reply_text("🎉 提交成功！管理员将尽快为您处理，请耐心等待。")
    except Exception as e:
        logger.error(f"转发失败: {e}")
        await update.message.reply_text("❌ 提交失败，请联系管理员。")
    
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """取消对话"""
    await update.message.reply_text(
        "已取消当前操作。您可以随时发送 /start 重新开始。",
        reply_markup=ReplyKeyboardRemove()
    )
    return ConversationHandler.END

def main():
    """启动机器人"""
    token = config.get("BOT_TOKEN")
    if token == "YOUR_BOT_TOKEN_HERE":
        print("错误: 请先在 bot_config.json 或代码中配置您的 BOT_TOKEN")
        return

    application = Application.builder().token(token).build()

    # 管理员命令
    application.add_handler(CommandHandler("setrate", set_rate))
    application.add_handler(CommandHandler("setaddr", set_addr))

    # 用户对话处理器
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, amount)],
            ACCOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, account)],
            HASH: [MessageHandler(filters.TEXT & ~filters.COMMAND, tx_hash)],
            PHOTO: [MessageHandler(filters.PHOTO, photo)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    application.add_handler(conv_handler)

    print("机器人正在运行...")
    application.run_polling()

if __name__ == "__main__":
    main()
