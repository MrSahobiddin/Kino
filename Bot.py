import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command                                         from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, ChatJoinRequest
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from aiogram.client.default import DefaultBotProperties
import aiosqlite                                                            import asyncio
from contextlib import suppress
from datetime import datetime, timedelta                                    
# Sozlamalar
BOT_TOKEN = "7715835619:AAE98Buxlson_WiyBPnxXF6GUxyFuxnusfQ"  # @BotFather dan olingan token
SUPER_ADMIN_ID = 5895427105  # Sizning Telegram IDingiz

# Logger sozlamalari
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler()]                                      )
logger = logging.getLogger(__name__)

# Bot va dispatcher - Yangi usul                                            bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode="HTML")
)
dp = Dispatcher()

# Ma'lumotlar bazasini yaratish
async def init_db():
    async with aiosqlite.connect("data.db") as db:
        # Users jadvali                                                             await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,                                                             join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")                                                               
        # Videos jadvali                                                            await db.execute("""
        CREATE TABLE IF NOT EXISTS videos (                                             code TEXT PRIMARY KEY,
            title TEXT,                                                                 file_id TEXT,
            added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP                          )""")
                                                                                    # Start text jadvali
        await db.execute("""                                                        CREATE TABLE IF NOT EXISTS start_text (
            id INTEGER PRIMARY KEY,                                                     text TEXT
        )""")

        # Admins jadvali
        await db.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY,
            added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
                                                                                    # Channels jadvali
        await db.execute("""
        CREATE TABLE IF NOT EXISTS channels (
            id INTEGER PRIMARY KEY AUTOINCREMENT,                                       link TEXT UNIQUE,
            added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
                                                                                    # Approved users jadvali
        await db.execute("""
        CREATE TABLE IF NOT EXISTS approved_users (
            user_id INTEGER PRIMARY KEY,
            approve_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
                                                                                    await db.commit()                                                   
# Yordamchi funksiyalar
async def is_admin(user_id):                                                    if user_id == SUPER_ADMIN_ID:
        return True
    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT 1 FROM admins WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchone() is not None

async def get_start_text():                                                     async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT text FROM start_text WHERE id = 1") as cursor:
            row = await cursor.fetchone()                                               return row[0] if row else "🎬 Kodni yuboring va kinoni oling!"

async def get_main_menu():
    keyboard = [
        [types.KeyboardButton(text="🎥 Kino qo'shish"), types.KeyboardButton(text="📋 Kodlar"), types.KeyboardButton(text="✏️ Start xabar")],
        [types.KeyboardButton(text="➕ Admin qo'shish"), types.KeyboardButton(text="➖ Admin o'chirish"), types.KeyboardButton(text="👥 Adminlar")],
        [types.KeyboardButton(text="➕ Kanal"), types.KeyboardButton(text=" ➖ Kanal"), types.KeyboardButton(text="📺 Kanallar")],
        [types.KeyboardButton(text="📊 Statistika"), types.KeyboardButton(text="📨 Xabar yuborish")],
        [types.KeyboardButton(text="❌ Kod o'chirish"), types.KeyboardButton(text="🧹 Tozalash")]
    ]
    return types.ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

async def is_user_approved(user_id):
    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT 1 FROM approved_users WHERE user_id = ?", (user_id,)) as cursor:
            return await cursor.fetchone() is not None

# /start komandasi
@dp.message(Command("start"))
async def start_command(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.username
    full_name = message.from_user.full_name

    async with aiosqlite.connect("data.db") as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
            (user_id, username, full_name)
        )
        await db.commit()
                                                                                if await is_admin(user_id):
        await message.answer("🔐 Admin paneliga xush kelibsiz!", reply_markup=await get_main_menu())
    else:
        if not await is_user_approved(user_id):
            async with aiosqlite.connect("data.db") as db:                                  async with db.execute("SELECT link FROM channels") as cursor:
                    channels = await cursor.fetchall()

            if channels:                                                                    builder = InlineKeyboardBuilder()
                for (link,) in channels:
                    builder.button(text="🔗 Kanalga a'zo bo'lish", url=link)
                builder.adjust(1)
                await message.answer(
                    "⚠️ Iltimos, quyidagi kanal(lar)ga a'zo bo'lish uchun so'rov yuboring:",
                    reply_markup=builder.as_markup()
                )
            else:                                                                           await message.answer("📭 Hali kanal qo'shilmagan.")
        else:
            await message.answer(await get_start_text())

# Kanalga qo'shilish so'rovi
@dp.chat_join_request()
async def handle_join_request(join_request: ChatJoinRequest):
    user_id = join_request.from_user.id

    async with aiosqlite.connect("data.db") as db:
        await db.execute("INSERT OR IGNORE INTO approved_users (user_id) VALUES (?)", (user_id,))
        await db.commit()

    await bot.send_message(
        chat_id=user_id,
        text="Marhamat kodni kiriting, maroqli hordiq!"
    )

    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT user_id FROM admins") as cursor:
            admins = await cursor.fetchall()

    for admin in admins:
        with suppress(Exception):
            await bot.send_message(
                chat_id=admin[0],
                text=f"🆕 Yangi foydalanuvchi: {join_request.from_user.full_name} (@{join_request.from_user.username}) kanalga a'zo bo'ldi."
            )

# Admin buyruqlari uchun handlerlar
video_data = {}

@dp.message(F.text == "🎥 Kino qo'shish")
async def add_video_step1(message: types.Message):
    if not await is_admin(message.from_user.id):                                    return
    await message.answer("🎥 Kino videosini yuboring:")

@dp.message(F.video)
async def save_video_step2(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    file_id = message.video.file_id
    video_data[message.from_user.id] = {"file_id": file_id}
    await message.answer("🔑 Ushbu video uchun kodni kiriting:")            
@dp.message(F.text & F.reply_to_message & (F.reply_to_message.text == "🔑 Ushbu video uchun kodni kiriting:"))
async def save_video_step3(message: types.Message):                             if not await is_admin(message.from_user.id):
        return

    user_id = message.from_user.id
    if user_id not in video_data:
        return await message.answer("❌ Xatolik yuz berdi. Qaytadan boshlang.")

    code = message.text.strip()                                                 video_data[user_id]["code"] = code
    await message.answer("🎬 Kino nomini kiriting:")
                                                                            @dp.message(F.text & F.reply_to_message & (F.reply_to_message.text == "🎬 Kino nomini kiriting:"))                                                      async def save_video_final(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    user_id = message.from_user.id
    if user_id not in video_data:                                                   return await message.answer("❌ Xatolik yuz berdi. Qaytadan boshlang.")

    title = message.text.strip()                                            
    async with aiosqlite.connect("data.db") as db:
        try:
            await db.execute(
                "INSERT INTO videos (code, title, file_id) VALUES (?, ?, ?)",
                (video_data[user_id]["code"], title, video_data[user_id]["file_id"])
            )
            await db.commit()
            await message.answer(
                f"✅ Kino muvaffaqiyatli qo'shildi!\n"
                f"🔗 Kodi: <code>{video_data[user_id]['code']}</code>\n"
                f"🎬 Nomi: {title}",
                reply_markup=await get_main_menu()
            )
            del video_data[user_id]
        except aiosqlite.IntegrityError:
            await message.answer("❌ Bu kod allaqachon mavjud. Boshqa kod kiriting.")
                                                                            @dp.message(F.text == "📋 Kodlar")                                          async def list_codes(message: types.Message):
    if not await is_admin(message.from_user.id):                                    return                                                              
    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT code, title FROM videos ORDER BY added_date DESC") as cursor:                                                                 rows = await cursor.fetchall()

    if not rows:
        await message.answer("📭 Hech qanday kod yo'q.")
        return                                                              
    result = []
    for code, title in rows:
        result.append(f"🎬 <b>{title}</b>\n🔗 <code>{code}</code>")

    await message.answer(                                                           "<b>📋 Barcha kodlar:</b>\n\n" + "\n\n".join(result),
        disable_web_page_preview=True                                           )

@dp.message(F.text == "✏️ Start xabar")
async def change_start_text(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("📝 Yangi start xabarini yuboring:")

@dp.message(F.reply_to_message & (F.reply_to_message.text == "📝 Yangi start xabarini yuboring:"))
async def change_start_text_confirm(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    new_text = message.text                                                 
    async with aiosqlite.connect("data.db") as db:                                  await db.execute("INSERT OR REPLACE INTO start_text (id, text) VALUES (1, ?)", (new_text,))
        await db.commit()

    await message.answer("✅ Start xabari yangilandi!", reply_markup=await get_main_menu())

@dp.message(F.text == "❌ Kod o'chirish")
async def delete_code_step1(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("🗑 O'chirmoqchi bo'lgan kodni yuboring:")          
@dp.message(F.text & F.reply_to_message & (F.reply_to_message.text == "🗑 O'chirmoqchi bo'lgan kodni yuboring:"))
async def delete_code_confirm(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    code = message.text.strip()

    async with aiosqlite.connect("data.db") as db:
        await db.execute("DELETE FROM videos WHERE code = ?", (code,))
        await db.commit()

    await message.answer(f"✅ Kod o'chirildi: <code>{code}</code>", reply_markup=await get_main_menu())
                                                                            @dp.message(F.text == "➕ Admin qo'shish")
async def add_admin_step1(message: types.Message):
    if message.from_user.id != SUPER_ADMIN_ID:
        return
    await message.answer("👤 Admin ID sini yuboring:")

@dp.message(F.text.isdigit() & F.reply_to_message & (F.reply_to_message.text == "👤 Admin ID sini yuboring:"))
async def add_admin_confirm(message: types.Message):
    if message.from_user.id != SUPER_ADMIN_ID:
        return

    admin_id = int(message.text)

    async with aiosqlite.connect("data.db") as db:                                  try:
            await db.execute("INSERT INTO admins (user_id) VALUES (?)", (admin_id,))
            await db.commit()
            await message.answer(f"✅ Admin qo'shildi: {admin_id}", reply_markup=await get_main_menu())
        except aiosqlite.IntegrityError:
            await message.answer("⚠️ Bu admin allaqachon mavjud")

@dp.message(F.text == "➖ Admin o'chirish")
async def remove_admin_step1(message: types.Message):
    if message.from_user.id != SUPER_ADMIN_ID:
        return
    await message.answer("👤 O'chirmoqchi bo'lgan admin ID:")

@dp.message(F.text.isdigit() & F.reply_to_message & (F.reply_to_message.text == "👤 O'chirmoqchi bo'lgan admin ID:"))
async def remove_admin_confirm(message: types.Message):                         if message.from_user.id != SUPER_ADMIN_ID:                                      return                                                              
    admin_id = int(message.text)

    async with aiosqlite.connect("data.db") as db:
        await db.execute("DELETE FROM admins WHERE user_id = ?", (admin_id,))
        await db.commit()
        await message.answer(f"✅ Admin o'chirildi: {admin_id}", reply_markup=await get_main_menu())                                                    
@dp.message(F.text == "👥 Adminlar")
async def show_admins(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
                                                                                async with aiosqlite.connect("data.db") as db:                                  async with db.execute("SELECT user_id FROM admins ORDER BY added_date DESC") as cursor:
            admins = await cursor.fetchall()

    if not admins:                                                                  await message.answer("📭 Hech qanday admin mavjud emas")
        return

    admin_list = "\n".join([f"👤 {admin[0]}" for admin in admins])
    await message.answer(f"<b>📋 Adminlar ro'yxati:</b>\n{admin_list}\n\n👑 Super admin: {SUPER_ADMIN_ID}")

@dp.message(F.text == "➕ Kanal")                                           async def add_channel_step1(message: types.Message):
    if not await is_admin(message.from_user.id):                                    return
    await message.answer("🔗 Kanalga maxsus taklif linkini yuboring:")      
@dp.message(F.text.startswith("https://t.me/") | F.text.startswith("@"))
async def add_channel_confirm(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    link = message.text
                                                                                async with aiosqlite.connect("data.db") as db:
        try:
            await db.execute("INSERT INTO channels (link) VALUES (?)", (link,))
            await db.commit()
            await message.answer(f"✅ Kanal qo'shildi: {link}", reply_markup=await get_main_menu())
        except aiosqlite.IntegrityError:
            await message.answer("⚠️ Bu kanal allaqachon qo'shilgan")
                                                                            # ➖ Kanal — inline tugmalar orqali kanal tanlash va o‘chirish
@dp.message(F.text == "➖ Kanal")
async def remove_channel_step1(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    # Bazadagi barcha kanallarni olamiz                                         async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT link FROM channels") as cursor:                   channels = await cursor.fetchall()                              
    # Agar kanal bo‘lmasa
    if not channels:
        await message.answer("📭 Hech qanday kanal mavjud emas.")                   return

    # Inline tugmalar yasaymiz
    builder = InlineKeyboardBuilder()
    for (link,) in channels:
        builder.button(text=link, callback_data=f"delete_channel:{link}")
    builder.adjust(1)  # Har bir tugma alohida qatorda bo‘ladi
                                                                                await message.answer(
        "🗑 O'chirmoqchi bo'lgan kanalni tanlang:",
        reply_markup=builder.as_markup()                                        )
                                                                            
# Callback orqali tanlangan kanalni bazadan o‘chiramiz
@dp.callback_query(F.data.startswith("delete_channel:"))
async def delete_channel_confirm(callback: types.CallbackQuery):
    if not await is_admin(callback.from_user.id):                                   return

    link = callback.data.split("delete_channel:")[1]

    async with aiosqlite.connect("data.db") as db:
        await db.execute("DELETE FROM channels WHERE link = ?", (link,))
        await db.commit()

    await callback.message.edit_text(f"✅ Kanal o'chirildi: {link}")            await callback.answer("Kanal o‘chirildi ✅")                            
@dp.message(F.text == "📺 Kanallar")                                        async def show_channels(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT link FROM channels ORDER BY added_date DESC") as cursor:                                                                      channels = await cursor.fetchall()

    if not channels:
        await message.answer("📭 Hech qanday kanal mavjud emas")
        return

    channel_list = "\n".join([f"🔗 {channel[0]}" for channel in channels])      await message.answer(f"<b>📺 Kanallar ro'yxati:</b>\n{channel_list}")                                                                               @dp.message(F.text == "📊 Statistika")
async def show_stats(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    async with aiosqlite.connect("data.db") as db:                                  async with db.execute("SELECT COUNT(*) FROM users") as cursor:
            user_count = (await cursor.fetchone())[0]

        async with db.execute("SELECT COUNT(*) FROM videos") as cursor:
            video_count = (await cursor.fetchone())[0]

        async with db.execute("SELECT COUNT(*) FROM approved_users") as cursor:                                                                                     approved_count = (await cursor.fetchone())[0]                   
        async with db.execute("SELECT COUNT(*) FROM admins") as cursor:                 admin_count = (await cursor.fetchone())[0]
stats_text = (
        f"📊 <b>Bot statistikasi:</b>\n\n"                                          f"👥 <b>Foydalanuvchilar:</b> {user_count}\n"
        f"✅ <b>Tasdiqlanganlar:</b> {approved_count}\n"
        f"🎞 <b>Kinolar:</b> {video_count}\n"
        f"👤 <b>Adminlar:</b> {admin_count}\n"
        f"📺 <b>Kanallar:</b> {channel_count}"                                  )

    await message.answer(stats_text)
                                                                            @dp.message(F.text == "📨 Xabar yuborish")                                  async def broadcast_step1(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
    await message.answer("✉️ Foydalanuvchilarga yuboriladigan xabaringizni yozing:")

@dp.message(F.text & F.reply_to_message & (F.reply_to_message.text == "✉️ Foydalanuvchilarga yuboriladigan xabaringizni yozing:"))
async def broadcast_confirm(message: types.Message):                            if not await is_admin(message.from_user.id):
        return                                                              
    text = message.text                                                     
    confirm_keyboard = ReplyKeyboardBuilder()                                   confirm_keyboard.row(types.KeyboardButton(text="✅ Xabar yuborish"))
    confirm_keyboard.row(types.KeyboardButton(text="❌ Bekor qilish"))

    await message.answer(
        f"📨 Quyidagi xabarni barcha foydalanuvchilarga yuborishni tasdiqlaysizmi?\n\n{text}",
        reply_markup=confirm_keyboard.as_markup(resize_keyboard=True)           )

@dp.message(F.text == "✅ Xabar yuborish")
async def broadcast_execute(message: types.Message):
    if not await is_admin(message.from_user.id):
        return
                                                                                text = message.reply_to_message.text.replace("✉️ Foydalanuvchilarga yuboriladigan xabaringizni yozing:", "").strip()                                                                                                                 async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT user_id FROM users") as cursor:
            users = await cursor.fetchall()

    success = 0
    failed = 0
    total = len(users)

    progress_msg = await message.answer(f"📨 Xabar yuborilmoqda... 0/{total}")                                                                          
    for i, (user_id,) in enumerate(users, 1):
        try:
            await bot.send_message(user_id, text)
            success += 1                                                                if i % 10 == 0:
                await progress_msg.edit_text(f"📨 Xabar yuborilmoqda... {i}/{total}")
            await asyncio.sleep(0.1)                                                except Exception as e:
            failed += 1

    await progress_msg.delete()
    await message.answer(
        f"✅ Xabar yuborish yakunlandi!\n\n"
        f"📊 Natijalar:\n"
        f"• Jami: {total}\n"
        f"• Muvaffaqiyatli: {success}\n"                                            f"• Xatolik: {failed}",
        reply_markup=await get_main_menu()
    )                                                                       
# Tozalash funksiyasi (soddalashtirilgan versiya)                           # 🧹 Tozalash menyusi — barcha tasdiqlangan foydalanuvchilarni o‘chirishdan oldin tasdiqlash                                                            @dp.message(F.text == "🧹 Tozalash")
async def cleanup_command(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    # Foydalanuvchilar sonini bazadan olamiz
    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT COUNT(*) FROM approved_users") as cursor:
            count = (await cursor.fetchone())[0]                            
    # Tasdiqlash tugmalari
    confirm_keyboard = ReplyKeyboardBuilder()
    confirm_keyboard.row(types.KeyboardButton(text="✅ Ha, hammasini tozalamoqchiman"))
    confirm_keyboard.row(types.KeyboardButton(text="❌ Yo'q, bekor qilish"))
                                                                                # Xabar yuborish
    await message.answer(
        f"⚠️ Rostan ham <b>BARCHA</b> tasdiqlangan foydalanuvchilarni tozalamoqchimisiz?\n"
        f"Bu <b>{count}</b> ta foydalanuvchini o'chirib yuboradi!\n"
        "❗ Bu jarayonni ortga qaytarib bo'lmaydi!",
        reply_markup=confirm_keyboard.as_markup(resize_keyboard=True)           )                                                                                                                                                   
# ✅ Ha — tozalashni bajarish
@dp.message(F.text == "✅ Ha, hammasini tozalamoqchiman")
async def execute_cleanup(message: types.Message):
    if not await is_admin(message.from_user.id):
        return

    async with aiosqlite.connect("data.db") as db:
        await db.execute("DELETE FROM approved_users")                              await db.commit()

        cursor = await db.execute("SELECT changes()")
        count = (await cursor.fetchone())[0]
                                                                                await message.answer(
        f"✅ Barcha tasdiqlangan foydalanuvchilar ({count}) tozalandi.\n"           "Endi ular qayta a'zo bo'lishlari kerak.",
        reply_markup=await get_main_menu()                                      )


# ❌ Bekor qilish
@dp.message(F.text == "❌ Yo'q, bekor qilish")
async def cancel_cleanup(message: types.Message):
    if not await is_admin(message.from_user.id):                                    return

    await message.answer(
        "🚫 Tozalash bekor qilindi.",
        reply_markup=await get_main_menu()
    )                                                                       
# Foydalanuvchilarga video yuborish                                         @dp.message(F.text)
async def send_video_by_code(message: types.Message):
    user_id = message.from_user.id
    text = message.text.strip()

    if await is_admin(user_id):
        return

    if not await is_user_approved(user_id):                                         return await start_command(message)

    async with aiosqlite.connect("data.db") as db:
        async with db.execute("SELECT file_id, title FROM videos WHERE code = ?", (text,)) as cursor:
            row = await cursor.fetchone()                                   
    if row:                                                                         file_id, title = row                                                        await message.answer_video(
            file_id,
            caption=f"🎬 <b>{title}</b>\n\nMaroqli tomosha!",
            protect_content=True
        )
    else:
        await message.answer("❌ Noto'g'ri kod yoki kino topilmadi.")

# Botni ishga tushirish
async def main():                                                               await init_db()
    logger.info("✅ Database initialized successfully")
    logger.info("✅ Starting bot...")
    await bot.delete_webhook(drop_pending_updates=True)                         await dp.start_polling(bot)

if __name__ == "__main__":                                                      try:
        asyncio.run(main())                                                     except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")
