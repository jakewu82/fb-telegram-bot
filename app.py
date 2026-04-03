import os
import time
import asyncio
import requests

from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, filters, ContextTypes

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options

BOT_TOKEN = os.getenv("BOT_TOKEN")

task_queue = []

def get_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    return webdriver.Chrome(options=options)

def fetch_images(url):
    driver = get_driver()
    driver.get(url)
    time.sleep(5)

    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
    time.sleep(3)

    imgs = driver.find_elements(By.TAG_NAME, "img")

    image_urls = []
    for img in imgs:
        src = img.get_attribute("src")
        if src and "scontent" in src:
            image_urls.append(src)

    driver.quit()
    return list(set(image_urls))

async def process_queue(app):
    while True:
        if task_queue:
            task = task_queue.pop(0)
            chat_id = task["chat_id"]
            url = task["url"]

            try:
                image_urls = fetch_images(url)

                if not image_urls:
                    await app.bot.send_message(chat_id, "❌ 抓不到圖片")
                    continue

                for img_url in image_urls[:5]:
                    await app.bot.send_photo(chat_id, img_url)

            except Exception as e:
                await app.bot.send_message(chat_id, f"❌ 錯誤：{e}")

        await asyncio.sleep(5)

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if "facebook.com" not in text:
        await update.message.reply_text("請傳 Facebook 連結")
        return

    task_queue.append({
        "chat_id": update.effective_chat.id,
        "url": text
    })

    await update.message.reply_text("✅ 已加入排隊")

async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    asyncio.create_task(process_queue(app))

    print("🚀 Bot 啟動")
    await app.run_polling()

if __name__ == "__main__":
    asyncio.run(main())
