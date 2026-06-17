"""
بوت تلكرام لتنزيل فيديوهات يوتيوب
- يشترط على المستخدم الاشتراك بقناة معينة قبل التنزيل (Force Subscribe)

التثبيت المطلوب:
    pip install pyTelegramBotAPI yt-dlp

ملاحظات مهمة قبل التشغيل:
1. لازم تضيف البوت كـ "أدمن" داخل القناة التي تريد فرض الاشتراك بها،
   وإلا لن يستطيع التحقق من حالة الأعضاء.
2. استخدم username القناة (مثل @mychannel) إذا كانت عامة،
   أو الـ chat id العددي (مثل -1001234567890) إذا كانت خاصة.
3. تحميل محتوى من يوتيوب قد يخالف شروط استخدام يوتيوب في بعض الحالات،
   فكون حذر باستخدام البوت ولا تستخدمه لإعادة نشر محتوى محمي بحقوق نشر.
"""

import os
import re
import telebot
from telebot import types
import yt_dlp

# ====== الإعدادات تجي من متغيرات البيئة (Environment Variables) ======
# هذا أأمن من كتابة التوكن مباشرة بالكود، وهو المطلوب عند الرفع لـ Railway
BOT_TOKEN = os.environ.get("BOT_TOKEN", "ضع_توكن_البوت_هنا")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@اسم_قناتك")
CHANNEL_LINK = os.environ.get("CHANNEL_LINK", "https://t.me/اسم_قناتك")
# ========================================================================

bot = telebot.TeleBot(BOT_TOKEN)

YOUTUBE_REGEX = re.compile(r"(youtube\.com|youtu\.be)")


def is_subscribed(user_id: int) -> bool:
    """يتحقق إذا المستخدم مشترك بالقناة المطلوبة."""
    try:
        member = bot.get_chat_member(CHANNEL_ID, user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        # عادة يحدث خطأ هنا إذا البوت ما هو أدمن بالقناة، أو القناة غلط
        return False


def subscribe_keyboard() -> types.InlineKeyboardMarkup:
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton("📢 اشترك بالقناة", url=CHANNEL_LINK))
    kb.add(types.InlineKeyboardButton("✅ تحققت، جربني", callback_data="check_sub"))
    return kb


@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "أهلاً! ابعتلي رابط فيديو من يوتيوب وراح أنزله لك بعد التأكد من اشتراكك بالقناة.",
    )


@bot.message_handler(func=lambda m: m.text and YOUTUBE_REGEX.search(m.text))
def handle_link(message):
    user_id = message.from_user.id
    if not is_subscribed(user_id):
        bot.send_message(
            message.chat.id,
            "⚠️ لازم تشترك بالقناة هذه أول قبل تستخدم البوت:",
            reply_markup=subscribe_keyboard(),
        )
        return
    download_and_send(message, message.text.strip())


@bot.callback_query_handler(func=lambda call: call.data == "check_sub")
def check_sub_callback(call):
    if is_subscribed(call.from_user.id):
        bot.answer_callback_query(call.id, "تم تأكيد الاشتراك ✅")
        bot.send_message(call.message.chat.id, "تمام! هسه ابعتلي رابط اليوتيوب.")
    else:
        bot.answer_callback_query(call.id, "لسا ما اشتركت بالقناة ❌", show_alert=True)


def download_and_send(message, url: str):
    chat_id = message.chat.id
    status_msg = bot.send_message(chat_id, "⏳ جاري تنزيل الفيديو...")

    filename = f"video_{message.from_user.id}.mp4"
    ydl_opts = {
        "format": "best[ext=mp4]/best",
        "outtmpl": filename,
        "quiet": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        with open(filename, "rb") as f:
            bot.send_video(chat_id, f, timeout=120)

    except Exception as e:
        bot.send_message(chat_id, f"❌ حدث خطأ أثناء التنزيل: {e}")

    finally:
        if os.path.exists(filename):
            os.remove(filename)
        bot.delete_message(chat_id, status_msg.message_id)


if __name__ == "__main__":
    print("البوت يعمل...")
    bot.infinity_polling()
