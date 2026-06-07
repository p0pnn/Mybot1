import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.error import TelegramError
from yt_dlp import YoutubeDL

# تفعيل نظام تسجيل الأخطاء داخلياً بدلاً من إطفاء البوت
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# ----------------- إعدادات البوت (تعديل مهم) -----------------
BOT_TOKEN = "8963371534:AAHaYJzFHqqWp3oyqF_mhHjVrAkoOkriJSE"
CHANNEL_USERNAME = "@fot_sprd"  # معرف قناتك مع الـ @
# -----------------------------------------------------------

# دالة التحقق من الاشتراك الإجباري - محمية من الكراش
async def check_subscription(user_id: int, context: ContextTypes.DEFAULT_TYPE) -> bool:
    try:
        member = await context.bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        if member.status in ['member', 'administrator', 'creator']:
            return True
    except Exception as e:
        logger.error("Error checking subscription: " + str(e))
        return True 
    return False

# أمر البدء /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user = update.effective_user
        if await check_subscription(user.id, context):
            await update.message.reply_text(
                f"أهلاً بك {user.first_name} في بوت التحميل العالمي  ⚡🚀\n\n"
                "أرسل لي أي رابط من (تيك توك، إنستغرام، يوتيوب، تويتر X، فيسبوك) وسأقوم بجلب المحتوى فوراً وبثوانٍ معدودة."
            )
        else:
            keyboard = [[InlineKeyboardButton("اضغط هنا للاشتراك بالقناة 📢", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text(
                f"عذراً عزيزي {user.first_name}، يجب عليك الاشتراك في القناة أولاً لتتمكن من استخدام البوت!",
                reply_markup=reply_markup
            )
    except Exception as e:
        logger.error("Error in start command: " + str(e))

# دالة معالجة وتحميل المحتوى الفائقة السرعة
async def handle_download(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        user_id = update.effective_user.id
        url = update.message.text

        if not await check_subscription(user_id, context):
            keyboard = [[InlineKeyboardButton("اضغط هنا للاشتراك بالقناة 📢", url=f"https://t.me/{CHANNEL_USERNAME.strip('@')}")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await update.message.reply_text("تنبيه! يرجى الاشتراك في القناة أولاً لإستخدام البوت:", reply_markup=reply_markup)
            return

        if not url.startswith(("http://", "https://")):
            await update.message.reply_text("الرجاء إرسال رابط صحيح يبدأ بـ http أو https.")
            return

        status_message = await update.message.reply_text("جاري استخراج الرابط المباشر بسرعة الصاروخ... ⚡⏳")

        # إعدادات فائقة للاتصال السريع وجلب الروابط مباشرة بدون تحميل للملف
        ydl_opts = {
            'format': 'best',             # جلب أفضل جودة مدمجة مباشرة
            'skip_download': True,        # ميزة جبارة: جلب الرابط فقط بدون تحميل الملف على السيرفر لتوفير الوقت
            'quiet': True,
            'no_warnings': True,
            'ignoreerrors': True,
            'nocheckcertificate': True,
            'no_color': True,
            'extractor_args': {
                'tiktok': {
                    'web_hostname': 't.tiktok.com',
                    'app_version': '24.1.3'
                },
                'twitter': {
                    'api': 'graphql'
                }
            },
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
            },
        }

        def extract_info():
            with YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(url, download=False)

        try:
            # استخراج معلومات الرابط في الخلفية بسرعة
            info = await asyncio.to_thread(extract_info)
            
            if not info:
                await status_message.edit_text("❌ عذراً، لم أستطع فك تشفير هذا الرابط. تأكد أنه منشور عام وليس لحساب خاص.")
                return

            await status_message.edit_text("جاري الرفع الفوري إلى تليجرام... 🚀")

            # التحقق إذا كان الرابط ألبوم صور أو فيديو منفرد
            if 'entries' in info:
                # إذا كان الرابط يحتوي على عدة ملفات (مثل ألبوم صور إنستا أو تيك توك)
                for entry in info['entries']:
                    if entry and 'url' in entry:
                        await update.message.reply_video(video=entry['url'], caption="تم التحميل بنجاح! ✅")
            else:
                # إذا كان فيديو منفرد (تيك توك، ريلز، تويتر، يوتيوب)
                direct_url = info.get('url') or info.get('requested_formats', [{}])[0].get('url')
                
                if direct_url:
                    # إرسال الفيديو مباشرة عبر الرابط المستخرج
                    await update.message.reply_video(video=direct_url, caption="تم التحميل بنجاح! ✅")
                else:
                    await status_message.edit_text("❌ فشل استخراج رابط الفيديو المباشر.")
                    return

            await status_message.delete()

        except Exception as download_error:
            logger.error("Download error: " + str(download_error))
            err_msg = str(download_error)[:100]
            await status_message.edit_text(f"❌ حدث خطأ أثناء المعالجة.\nالسبب:\n`{err_msg}`")

    except Exception as global_error:
        logger.error("Global error: " + str(global_error))

def main():
    try:
        application = Application.builder().token(BOT_TOKEN).build()
        application.add_handler(CommandHandler("start", start))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_download))

        print("The Lightning Bot is running successfully...")
        application.run_polling()
    except Exception as main_error:
        print("Main engine error: " + str(main_error))

if __name__ == '__main__':
    main()
