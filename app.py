import os
import time
import asyncio
import requests

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN")

task_queue = []

# =========================
# 不用 Selenium（改API抓圖）
# =========================
def fetch_images(url):
    try:
        res = requests.get(url)
        html = res.text

        # 簡單抓 og:image（Facebook通常有）
        import re
        matches = re.findall(r'property="og:image" content="(.*?)"', html)

        return list(set(matches))
    except:
        return []

# =========================
# 背景處理
# =========================
async def process_queue(app):
    while True:
        if task_queue:
            task = task_queue.pop(0)
            chat_id = task["chat_id"]
            url = task["url"]

            try:
                image_urls = fetch_images(url)

                if not image_urls:
                    await app.bot.send_message(chat_id, "❌ 抓不到圖片（FB限制）")
                    continue

                for img_url in image_urls[:3]:
                    await app.bot.send_photo(chat_id, img_url)

            except Exception as e:
                await app.bot.send_message(chat_id, f"❌ 錯誤：{e}")

        await asyncio.sleep(5)

# =========================
# 收訊息
# =========================
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if "facebook.com" not in text:
        await update.message.reply_text("請傳 Facebook 連結")
        return

    task_queue.append({
        "chat_id": update.effective_chat.id,
        "url": text
    })

    await update.message.reply_text("✅ 已加入排隊（免費版）")

# =========================
# 主程式
# =========================
async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    asyncio.create_task(process_queue(app))

    print("🚀 Bot 啟動")
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())