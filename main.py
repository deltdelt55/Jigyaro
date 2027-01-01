import asyncio
import copy
import html
import json
import logging
import os
import random
import time

import asyncpg
from dotenv import load_dotenv
from aiogram import BaseMiddleware, Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery, InputMediaPhoto, InlineKeyboardButton,
    InlineKeyboardMarkup, LabeledPrice, PreCheckoutQuery,
    KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove,
)

logging.basicConfig(level=logging.INFO)
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
DATABASE_URL = (
    os.getenv("DATABASE_URL")
    or os.getenv("POSTGRES_URL")
    or os.getenv("POSTGRESQL_URL")
)
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
PAY_CONTACT = os.getenv("PAY_CONTACT", "@your_contact")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is missing")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

MIN_AGE = 18
REPORTS_TO_HIDE = 5
MAX_PHOTOS = 5
MAX_PHOTOS_VIP = 10
MAX_NAME = 30
MAX_CITY = 30
MAX_ABOUT = 300
MAX_LIKE_MSG = 200

PLANS = {
    "d1": (1, 9),
    "d3": (3, 19),
    "d7": (7, 34),
    "d30": (30, 59),
}

VIP_PLANS = {
    "d1": {
        "days": 1,
        "price": 9,
        "title": "VIP 1 day",
        "description": "VIP access for 1 day",
    },
    "d3": {
        "days": 3,
        "price": 19,
        "title": "VIP 3 days",
        "description": "VIP access for 3 days",
    },
    "d7": {
        "days": 7,
        "price": 34,
        "title": "VIP 7 days",
        "description": "VIP access for 7 days",
    },
    "d30": {
        "days": 30,
        "price": 59,
        "title": "VIP 30 days",
        "description": "VIP access for 30 days",
    },
}

FREE_LIMITS = {
    "likes": 30,
    "messages": 3,
}

VIP_LIMITS = {
    "likes": 999999,
    "messages": 20,
}

FREE_LIKES_PER_DAY = 30
REF_DAYS = 3
REF_MAX = 20
FREE_LIKE_MSGS_PER_DAY = 3
VIP_LIKE_MSGS_PER_DAY = 20

BACKUP_EVERY_HOURS = 6
BACKUPS_KEEP = 40
BOOT_TIME = time.time()

pool = None
db = {"users": {}, "payments": []}
save_lock = asyncio.Lock()
save_task = None


# ---------------------------------------------------------------- texts

TEXTS = {
    "en": {
        "choose_lang": "Choose your language",
        "menu": "Choose an action",
        "btn_create": "📝 Create profile",
        "btn_browse": "👀 Browse profiles",
        "btn_my": "👤 My profile",
        "btn_delete": "🗑 Delete profile",
        "btn_lang": "🌐 Language",
        "ask_name": "What is your name?",
        "ask_age": "How old are you?",
        "age_bad": "Please send your age as a number.",
        "age_minor": "Sorry, this bot is only for people 18 and older.",
        "ask_city": "Which city are you from?",
        "ask_gender": "Select your gender.",
        "g_male": "👨 Man",
        "g_female": "👩 Woman",
        "ask_looking": "Who do you want to meet?",
        "l_male": "👨 Men",
        "l_female": "👩 Women",
        "l_any": "👥 Anyone",
        "use_buttons": "Please use the buttons below.",
        "ask_about": "Tell us about yourself in a few sentences.",
        "ask_photo": "Send up to {max} photos one by one, then press Done.",
        "btn_done": "✅ Done",
        "photo_added": "Photo {n}/{max} added.",
        "need_photo": "Send at least one photo first.",
        "too_long": "Too long. Maximum is {max} characters, yours is {n}.",
        "photo_bad": "Please send a photo.",
        "text_only": "Please send text.",
        "saved": "Profile saved.",
        "no_profile": "You don't have a profile yet.",
        "need_profile": "Create your profile first.",
        "no_more": "No new profiles for now. Come back later.",
        "like": "❤️ Like",
        "skip": "➡️ Skip",
        "report": "🚩 Report",
        "match": "💘 It's a match! Say hi to ",
        "reported": "Report received.",
        "deleted": "Your profile has been deleted.",
        "lang_set": "Language changed.",
        "btn_invite": "🎁 Invite a friend",
        "invite_text": "Invite friends and get +{days} days of VIP for each friend who creates a profile.\n\nYour link:\n{link}\n\nInvited so far: {n}",
        "ref_reward": "🎁 Your friend joined! +{days} days of VIP added.",
        "like_msg": "💌 Like + message",
        "ask_like_msg": "Write a short message (up to {max} characters).",
        "btn_cancel": "❌ Cancel",
        "cancelled": "Cancelled.",
        "like_msg_in": "💌 Someone liked you and wrote:\n«{text}»",
        "like_msg_sent": "Sent.",
        "msg_limit": "Message limit for today reached. VIP has a higher limit.",
        "btn_search": "🔎 Who I'm looking for",
        "vip_only_search": "Choosing who to look for is a VIP feature.",
        "search_saved": "Saved.",
        "need_username": "You have no Telegram username. Set one in Telegram Settings.",
        "btn_vip": "⭐ VIP",
        "btn_likes": "❤️ Who liked me",
        "vip_info": "⭐ VIP:\n• Your profile is shown more often\n• VIP badge\n• See who liked you\n• Up to {photos} photos\n• Unlimited likes (free: {free} per day)\n• Choose who to see\n• More messages with likes ({msgs_vip} a day instead of {msgs_free})",
        "vip_active": "Your VIP is active until {date}.",
        "invoice_title": "VIP",
        "invoice_desc": "VIP access for {days} days",
        "choose_plan": "Choose a plan:",
        "plan_label": "{days} d — {price} ⭐",
        "vip_thanks": "Thank you! VIP is active until {date}.",
        "likes_limit": "Daily like limit reached. Get VIP for unlimited likes.",
        "likes_teaser": "{n} people liked you. Get VIP to see who.",
        "no_likes": "No new likes yet.",
        "paysupport": "Payment help and refunds: write to {contact}.",
    },
    
        "ru": {
        "choose_lang": "Выбери язык",
        "menu": "Выбери действие",
        "btn_create": "📝 Создать анкету",
        "btn_browse": "👀 Смотреть анкеты",
        "btn_my": "👤 Моя анкета",
        "btn_delete": "🗑 Удалить анкету",
        "btn_lang": "🌐 Язык",
        "ask_name": "Как тебя зовут?",
        "ask_age": "Сколько тебе лет?",
        "age_bad": "Напиши возраст числом.",
        "age_minor": "Извини, бот только для тех, кому 18 и больше.",
        "ask_city": "Из какого ты города?",
        "ask_gender": "Укажи свой пол.",
        "g_male": "👨 Мужчина",
        "g_female": "👩 Женщина",
        "ask_looking": "Кого ты хочешь найти?",
        "l_male": "👨 Мужчин",
        "l_female": "👩 Женщин",
        "l_any": "👥 Всех",
        "use_buttons": "Пользуйся кнопками ниже.",
        "ask_about": "Расскажи о себе в паре предложений.",
        "ask_photo": "Пришли до {max} фото по одному, потом нажми «Готово».",
        "btn_done": "✅ Готово",
        "photo_added": "Фото {n}/{max} добавлено.",
        "need_photo": "Сначала пришли хотя бы одно фото.",
        "too_long": "Слишком длинно. Максимум {max} символов, у тебя {n}.",
        "photo_bad": "Пришли именно фото.",
        "text_only": "Пришли текстом.",
        "saved": "Анкета сохранена.",
        "no_profile": "У тебя ещё нет анкеты.",
        "need_profile": "Сначала создай свою анкету.",
        "no_more": "Новых анкет пока нет. Загляни позже.",
        "like": "❤️ Нравится",
        "skip": "➡️ Дальше",
        "report": "🚩 Пожаловаться",
        "match": "💘 Взаимная симпатия! Напиши: ",
        "reported": "Жалоба принята.",
        "deleted": "Твоя анкета удалена.",
        "lang_set": "Язык изменён.",
        "btn_invite": "🎁 Пригласить друга",
        "invite_text": "Приглашай друзей и получай +{days} дн. VIP за каждого, кто создаст анкету.\n\nТвоя ссылка:\n{link}\n\nПриглашено: {n}",
        "ref_reward": "🎁 Твой друг присоединился! +{days} дн. VIP добавлено.",
        "like_msg": "💌 Лайк с сообщением",
        "ask_like_msg": "Напиши короткое сообщение (до {max} символов).",
        "btn_cancel": "❌ Отмена",
        "cancelled": "Отменено.",
        "like_msg_in": "💌 Тебя лайкнули и написали:\n«{text}»",
        "like_msg_sent": "Отправлено.",
        "msg_limit": "Лимит сообщений на сегодня закончился. С VIP он больше.",
        "btn_search": "🔎 Кого ищу",
        "vip_only_search": "Выбор, кого искать, доступен только с VIP.",
        "search_saved": "Сохранено.",
        "need_username": "У тебя нет @юзернейма в Telegram. Установи его в настройках.",
        "btn_vip": "⭐ VIP",
        "btn_likes": "❤️ Кто лайкнул",
        "vip_info": "⭐ VIP:\n• Анкету показывают чаще\n• Значок VIP\n• Видно, кто тебя лайкнул\n• До {photos} фото\n• Безлимитные лайки (бесплатно: {free} в день)\n• Выбор, кого искать\n• Больше сообщений с лайком ({msgs_vip} в день вместо {msgs_free})",
        "vip_active": "Твой VIP активен до {date}.",
        "invoice_title": "VIP",
        "invoice_desc": "VIP на {days} дн.",
        "choose_plan": "Выбери тариф:",
        "plan_label": "{days} дн. — {price} ⭐",
        "vip_thanks": "Спасибо! VIP активен до {date}.",
        "likes_limit": "Лимит лайков на сегодня закончился. С VIP лайки безлимитные.",
        "likes_teaser": "Тебя лайкнули: {n}. С VIP ты увидишь, кто.",
        "no_likes": "Новых лайков пока нет.",
        "paysupport": "Вопросы по оплате и возврату: пиши {contact}.",

        "vip_description": "⭐ VIP — выбери подходящий тариф.",
        "error": "Произошла ошибка.",
        "payment_error": "Не удалось подтвердить оплату. Попробуй ещё раз.",
        "payment_success": "Оплата прошла успешно! VIP активирован до:",
        "payment_support": "По вопросам оплаты и возврата напиши: {contact}.",
        "payment_refunded": "Твой платёж возвращён.",
        "referrals_count": "Приглашено друзей",
        "vip_search_only": "Выбор, кого искать, доступен только с VIP.",
        "search_instruction": "Выбери, кого ты хочешь видеть в поиске.",
        "likes_vip_only": "Просмотр тех, кто тебя лайкнул, доступен только с VIP.",
        "who_liked_title": "Тебя лайкнули",
        "user_not_found": "Пользователь не найден.",
        "write_like_message": "Напиши сообщение, которое отправить вместе с лайком.",
        "text_too_long": "Сообщение слишком длинное. Максимум 200 символов.",
        "daily_message_limit": "Дневной лимит сообщений исчерпан.",
        "new_like_message": "💌 Тебе отправили лайк с сообщением:",
        "match_found": "💘 У вас взаимная симпатия!",
        "message_sent": "Сообщение отправлено.",
        "choose_looking": "Кого ты хочешь найти?",
        "choose_option": "Выбери один из предложенных вариантов.",
        "profile_not_found": "Анкета не найдена.",
        "looking_updated": "Настройки поиска обновлены.",
        "profile_created": "Анкета создана.",
        "invalid_name": "Введи имя длиной от 1 до 30 символов.",
        "enter_age": "Сколько тебе лет?",
        "invalid_age": "Введи возраст числом.",
        "age_minimum": "Минимальный возраст:",
        "choose_gender": "Выбери свой пол.",
        "enter_city": "Введи свой город.",
        "invalid_city": "Название города должно содержать от 1 до 30 символов.",
        "enter_about": "Расскажи немного о себе (до 300 символов).",
        "about_too_long": "Описание слишком длинное. Максимум 300 символов.",
        "send_photo": "Отправь хотя бы одну фотографию. Можно добавить несколько.",
        "photo_limit": "Достигнут лимит фотографий.",
        "send_photo_or_done": "Отправь фотографию или нажми «Готово».",
        "cannot_like_self": "Нельзя поставить лайк самому себе.",
        "daily_like_limit": "Дневной лимит лайков исчерпан.",
        "new_like": "❤️ Кто-то поставил тебе лайк!",
        "like_sent": "Лайк отправлен.",
        "report_sent": "Жалоба отправлена.",
    },

    "hy": {
        "choose_lang": "Ընտրեք լեզուն",
        "menu": "Ընտրեք գործողությունը",
        "btn_create": "📝 Լրացնել հարցաթերթիկ",
        "btn_browse": "👀 Դիտել հարցաթերթիկները",
        "btn_my": "👤 Իմ հարցաթերթիկը",
        "btn_delete": "🗑 Ջնջել հարցաթերթիկը",
        "btn_lang": "🌐 Լեզու",
        "ask_name": "Ինչպե՞ս է ձեր անունը։",
        "ask_age": "Քանի՞ տարեկան եք։",
        "age_bad": "Գրեք տարիքը թվով։",
        "age_minor": "Բոտից կարող են օգտվել միայն 18 և ավելի տարեկանները։",
        "ask_city": "Ո՞ր քաղաքից եք։",
        "ask_gender": "Նշեք ձեր սեռը։",
        "g_male": "👨 Տղամարդ",
        "g_female": "👩 Կին",
        "ask_looking": "Ում հետ եք ցանկանում ծանոթանալ։",
        "l_male": "👨 Տղամարդկանց",
        "l_female": "👩 Կանանց",
        "l_any": "👥 Բոլորին",
        "use_buttons": "Խնդրում եմ օգտվեք ստորև կոճակներից։",
        "ask_about": "Պատմեք ձեր մասին մի քանի նախադասությամբ։",
        "ask_photo": "Ուղարկեք մինչև {max} լուսանկար, հետո սեղմեք «Պատրաստ է»։",
        "btn_done": "✅ Պատրաստ է",
        "photo_added": "Լուսանկար {n}/{max} ավելացվեց։",
        "need_photo": "Նախ ուղարկեք առնվազն մեկ լուսանկար։",
        "too_long": "Չափազանց երկար է։ Առավելագույնը {max} նիշ է, ձեր տեքստը՝ {n}։",
        "photo_bad": "Խնդրում եմ ուղարկել լուսանկար։",
        "text_only": "Խնդրում եմ գրել տեքստով։",
        "saved": "Հարցաթերթիկը պահպանվեց։",
        "no_profile": "Դուք դեռ հարցաթերթիկ չունեք։",
        "need_profile": "Նախ լրացրեք ձեր հարցաթերթիկը։",
        "no_more": "Առայժմ նոր հարցաթերթիկներ չկան։",
        "like": "❤️ Դուր եկավ",
        "skip": "➡️ Հաջորդը",
        "report": "🚩 Բողոքել",
        "match": "💘 Փոխադարձ համակրանք։ Գրեք՝ ",
        "reported": "Բողոքն ընդունված է։",
        "deleted": "Ձեր հարցաթերթիկը ջնջված է։",
        "lang_set": "Լեզուն փոխվեց։",
        "btn_invite": "🎁 Հրավիրել ընկերոջը",
        "invite_text": "Հրավիրեք ընկերներին և ստացեք +{days} օր VIP յուրաքանչյուր ընկերոջ համար, ով կլրացնի հարցաթերթիկ։\n\nՁեր հղումը՝\n{link}\n\nՀրավիրվել է՝ {n}",
        "ref_reward": "🎁 Ձեր ընկերը միացավ։ Ավելացվեց +{days} օր VIP։",
        "like_msg": "💌 Լայք հաղորդագրությամբ",
        "ask_like_msg": "Գրեք կարճ հաղորդագրություն (մինչև {max} նիշ)։",
        "btn_cancel": "❌ Չեղարկել",
        "cancelled": "Չեղարկվեց։",
        "like_msg_in": "💌 Ձեզ հավանել են և գրել են՝\n«{text}»",
        "like_msg_sent": "Ուղարկվեց։",
        "msg_limit": "Այսօրվա հաղորդագրությունների սահմանաչափը լրացավ։",
        "btn_search": "🔎 Ում եմ փնտրում",
        "vip_only_search": "Ում փնտրելու ընտրությունը հասանելի է միայն VIP-ով։",
        "search_saved": "Պահպանվեց։",
        "need_username": "Դուք Telegram-ում @username չունեք։ Սահմանեք այն կարգավորումներում։",
        "btn_vip": "⭐ VIP",
        "btn_likes": "❤️ Ով է հավանել",
        "vip_info": "⭐ VIP.\n• Ձեր հարցաթերթիկը ավելի հաճախ է ցուցադրվում\n• VIP նշան\n• Տեսնում եք, թե ով է ձեզ հավանել\n• Մինչև {photos} լուսանկար\n• Անսահմանափակ լայքեր (անվճար՝ օրական {free})\n• Ընտրություն՝ ում փնտրել\n• Ավելի շատ հաղորդագրություններ լայքի հետ ({msgs_vip}՝ {msgs_free}-ի փոխարեն)",
        "vip_active": "Ձեր VIP-ը ակտիվ է մինչև {date}։",
        "invoice_title": "VIP",
        "invoice_desc": "VIP {days} օրով",
        "choose_plan": "Ընտրեք փաթեթը՝",
        "plan_label": "{days} օր — {price} ⭐",
        "vip_thanks": "Շնորհակալություն։ VIP-ը ակտիվ է մինչև {date}։",
        "likes_limit": "Այսօրվա լայքերի սահմանաչափը լրացավ։",
        "likes_teaser": "Ձեզ հավանել են՝ {n} հոգի։ VIP-ով կտեսնեք, թե ովքեր։",
        "no_likes": "Նոր լայքեր դեռ չկան։",
        "paysupport": "Վճարման և վերադարձի հարցերով գրեք՝ {contact}։",

        "vip_description": "⭐ VIP․ ընտրեք համապատասխան փաթեթը։",
        "error": "Սխալ է տեղի ունեցել։",
        "payment_error": "Չհաջողվեց հաստատել վճարումը։ Փորձեք կրկին։",
        "payment_success": "Վճարումը հաջողվեց։ VIP-ը ակտիվ է մինչև՝",
        "payment_support": "Վճարման հարցերով գրեք՝ {contact}։",
        "payment_refunded": "Ձեր վճարումը վերադարձվել է։",
        "referrals_count": "Հրավիրված ընկերներ",
        "vip_search_only": "Որոնման ընտրությունը հասանելի է միայն VIP-ով։",
        "search_instruction": "Ընտրեք, թե ում եք ցանկանում տեսնել որոնման մեջ։",
        "likes_vip_only": "Ձեզ հավանածներին տեսնելը հասանելի է միայն VIP-ով։",
        "who_liked_title": "Ձեզ հավանել են",
        "user_not_found": "Օգտատերը չի գտնվել։",
        "write_like_message": "Գրեք հաղորդագրություն, որը կուղարկվի հավանելու հետ։",
        "text_too_long": "Հաղորդագրությունը չափազանց երկար է։ Առավելագույնը 200 նիշ։",
        "daily_message_limit": "Օրվա հաղորդագրությունների սահմանաչափը լրացել է։",
        "new_like_message": "💌 Ձեզ հավանել են և հաղորդագրություն են ուղարկել։",
        "match_found": "💘 Դուք փոխադարձ համակրանք ունեք։",
        "message_sent": "Հաղորդագրությունն ուղարկվեց։",
        "choose_looking": "Ո՞ւմ եք ցանկանում գտնել։",
        "choose_option": "Ընտրեք առաջարկված տարբերակներից մեկը։",
        "profile_not_found": "Հարցաթերթիկը չի գտնվել։",
        "looking_updated": "Որոնման կարգավորումները թարմացվել են։",
        "profile_created": "Հարցաթերթիկը ստեղծվեց։",
        "invalid_name": "Մուտքագրեք անուն՝ 1-ից 30 նիշ։",
        "enter_age": "Քանի՞ տարեկան եք։",
        "invalid_age": "Մուտքագրեք տարիքը թվով։",
        "age_minimum": "Նվազագույն տարիքը՝",
        "choose_gender": "Ընտրեք ձեր սեռը։",
        "enter_city": "Մուտքագրեք ձեր քաղաքը։",
        "invalid_city": "Քաղաքի անունը պետք է լինի 1-ից 30 նիշ։",
        "enter_about": "Պատմեք ձեր մասին (մինչև 300 նիշ)։",
        "about_too_long": "Նկարագրությունը չափազանց երկար է։ Առավելագույնը 300 նիշ։",
        "send_photo": "Ուղարկեք առնվազն մեկ լուսանկար։",
        "photo_limit": "Լուսանկարների սահմանաչափը լրացել է։",
        "send_photo_or_done": "Ուղարկեք լուսանկար կամ սեղմեք «Պատրաստ է»։",
        "cannot_like_self": "Չեք կարող հավանել ձեր սեփական հարցաթերթիկը։",
        "daily_like_limit": "Օրվա հավանումների սահմանաչափը լրացել է։",
        "new_like": "❤️ Ինչ-որ մեկը հավանել է ձեզ։",
        "like_sent": "Հավանումն ուղարկվեց։",
        "report_sent": "Բողոքն ուղարկվեց։",
    },
}

LANG_NAMES = {"en": "English", "ru": "Русский", "hy": "Հայերեն"}


# ---------------------------------------------------------------- PostgreSQL storage

async def init_db():
    global pool, db
    pool = await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=5)

    async with pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS jigyaro_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                data JSONB NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS jigyaro_backups (
                id BIGSERIAL PRIMARY KEY,
                data JSONB NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)

        row = await conn.fetchrow(
            "SELECT data FROM jigyaro_state WHERE id = 1"
        )

        if row:
            db = row["data"]
            if isinstance(db, str):
                db = json.loads(db)
        else:
            db = {"users": {}, "payments": []}
            await conn.execute(
                "INSERT INTO jigyaro_state (id, data) VALUES (1, $1::jsonb)",
                json.dumps(db, ensure_ascii=False),
            )

    db.setdefault("users", {})
    db.setdefault("payments", [])
    logging.info("PostgreSQL database initialized")


async def _write_db(snapshot):
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO jigyaro_state (id, data, updated_at)
            VALUES (1, $1::jsonb, NOW())
            ON CONFLICT (id)
            DO UPDATE SET data = EXCLUDED.data, updated_at = NOW()
            """,
            json.dumps(snapshot, ensure_ascii=False),
        )


def save_db():
    global save_task
    if pool is None:
        return

    snapshot = copy.deepcopy(db)

    async def writer():
        async with save_lock:
            await _write_db(snapshot)

    try:
        loop = asyncio.get_running_loop()
        save_task = loop.create_task(writer())
    except RuntimeError:
        logging.exception("Could not schedule database save")


async def flush_db():
    if pool is None:
        return

    if save_task and not save_task.done():
        try:
            await save_task
        except Exception:
            logging.exception("Previous database save failed")

    async with save_lock:
        await _write_db(copy.deepcopy(db))


def get_user(uid):
    uid = str(uid)

    if uid not in db["users"]:
        db["users"][uid] = {
            "lang": None,
            "profile": None,
            "seen": [],
            "likes": [],
            "reports": [],
            "banned": False,
            "vip_until": 0,
            "likes_day": "",
            "likes_today": 0,
            "joined": time.time(),
            "source": None,
            "ref_count": 0,
            "ref_rewarded": False,
        }

    user = db["users"][uid]
    user.setdefault("seen", [])
    user.setdefault("likes", [])
    user.setdefault("reports", [])
    user.setdefault("banned", False)
    user.setdefault("vip_until", 0)
    user.setdefault("ref_count", 0)
    return user


def tr(uid, key):
    lang = get_user(uid).get("lang") or "en"
    translations = TEXTS.get(lang, TEXTS["en"])
    return translations.get(key, TEXTS["en"].get(key, key))


def btn(key):
    return F.text.in_({TEXTS[lang][key] for lang in TEXTS})


# ---------------------------------------------------------------- keyboards

def menu_kb(uid):
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(uid, "btn_browse"))],
            [
                KeyboardButton(text=tr(uid, "btn_likes")),
                KeyboardButton(text=tr(uid, "btn_vip")),
            ],
            [
                KeyboardButton(text=tr(uid, "btn_search")),
                KeyboardButton(text=tr(uid, "btn_invite")),
            ],
            [
                KeyboardButton(text=tr(uid, "btn_create")),
                KeyboardButton(text=tr(uid, "btn_my")),
            ],
            [
                KeyboardButton(text=tr(uid, "btn_delete")),
                KeyboardButton(text=tr(uid, "btn_lang")),
            ],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def lang_kb():
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(text=name, callback_data="lang:" + code)
            for code, name in LANG_NAMES.items()
        ]]
    )


def gender_kb(uid):
    return ReplyKeyboardMarkup(
        keyboard=[[
            KeyboardButton(text=tr(uid, "g_male")),
            KeyboardButton(text=tr(uid, "g_female")),
        ]],
        resize_keyboard=True,
        is_persistent=True,
    )


def looking_kb(uid):
    return ReplyKeyboardMarkup(
        keyboard=[[
            KeyboardButton(text=tr(uid, "l_male")),
            KeyboardButton(text=tr(uid, "l_female")),
            KeyboardButton(text=tr(uid, "l_any")),
        ]],
        resize_keyboard=True,
        is_persistent=True,
    )


def cancel_kb(uid):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=tr(uid, "btn_cancel"))]],
        resize_keyboard=True,
        is_persistent=True,
    )


def done_kb(uid):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=tr(uid, "btn_done"))]],
        resize_keyboard=True,
        is_persistent=True,
    )


def profile_kb(uid, target):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=tr(uid, "like"),
                    callback_data="like:" + str(target),
                ),
                InlineKeyboardButton(
                    text=tr(uid, "skip"),
                    callback_data="skip:" + str(target),
                ),
            ],
            [
                InlineKeyboardButton(
                    text=tr(uid, "like_msg"),
                    callback_data="msg:" + str(target),
                )
            ],
            [
                InlineKeyboardButton(
                    text=tr(uid, "report"),
                    callback_data="report:" + str(target),
                )
            ],
        ]
    )


# ---------------------------------------------------------------- states

class Anketa(StatesGroup):
    name = State()
    age = State()
    gender = State()
    looking = State()
    city = State()
    about = State()
    photo = State()


class LikeMessage(StatesGroup):
    waiting = State()


class SetLooking(StatesGroup):
    looking = State()


# ---------------------------------------------------------------- helpers

def match_choice(value, mapping):
    value = (value or "").strip()

    for lang in TEXTS:
        for code, key in mapping.items():
            if value == TEXTS[lang][key]:
                return code

    return None


GENDER_KEYS = {
    "male": "g_male",
    "female": "g_female",
}

LOOKING_KEYS = {
    "male": "l_male",
    "female": "l_female",
    "any": "l_any",
}


def default_looking(gender):
    return "female" if gender == "male" else "male"


def contact_html(uid, name):
    user = db["users"].get(str(uid), {})
    username = user.get("username")

    if username:
        return (
            f'<a href="https://t.me/{html.escape(username)}">'
            f'{html.escape(name)}</a>'
        )

    return html.escape(name)


def contact_text(uid):
    user = db["users"].get(str(uid), {})
    username = user.get("username")

    if username:
        return f"Контакт: @{username}"

    return f"Telegram ID: {uid}"


async def too_long(message, value, maximum):
    if len(value) > maximum:
        await message.answer(
            tr(message.from_user.id, "too_long").format(
                max=maximum,
                n=len(value),
            )
        )
        return True

    return False


def profile_caption(profile, vip=False):
    name = html.escape(str(profile.get("name", "")))
    city = html.escape(str(profile.get("city", "")))
    about = html.escape(str(profile.get("about", "")))
    age = profile.get("age", "")
    badge = " ⭐ VIP" if vip else ""

    return (
        f"<b>{name}, {age}{badge}</b>\n"
        f"📍 {city}\n\n"
        f"{about}"
    )


async def send_profile(chat_id, profile, reply_markup=None, vip=False):
    photos = profile.get("photos", [])
    caption = profile_caption(profile, vip)

    if not photos:
        await bot.send_message(
            chat_id,
            caption,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
        return

    if len(photos) == 1:
        await bot.send_photo(
            chat_id,
            photos[0],
            caption=caption,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
        return

    media = [
        InputMediaPhoto(
            media=photo,
            caption=caption if index == 0 else None,
            parse_mode="HTML" if index == 0 else None,
        )
        for index, photo in enumerate(photos[:10])
    ]

    await bot.send_media_group(chat_id, media)

    if reply_markup:
        await bot.send_message(
            chat_id,
            " ",
            reply_markup=reply_markup,
        )

# ---------------------------------------------------------------- referrals and profile search

async def reward_referrer(uid):
    user = get_user(uid)
    referrer = user.get("source")

    if not referrer or user.get("ref_rewarded"):
        return

    referrer = str(referrer)

    if referrer == str(uid):
        return

    parent = db["users"].get(referrer)

    if not parent:
        return

    parent.setdefault("ref_count", 0)

    if parent["ref_count"] >= REF_MAX:
        return

    parent["ref_count"] += 1
    parent["vip_until"] = max(
        parent.get("vip_until", 0),
        time.time(),
    ) + REF_DAYS * 86400

    user["ref_rewarded"] = True
    save_db()

    try:
        await bot.send_message(
            int(referrer),
            tr(referrer, "ref_reward").format(days=REF_DAYS),
        )
    except Exception:
        logging.exception("Could not send referral reward notification")


async def send_next(chat_id, uid):
    uid = str(uid)
    me = get_user(uid)

    if not me.get("profile"):
        await bot.send_message(chat_id, tr(uid, "need_profile"))
        return

    candidates = []

    for other_id, other in db["users"].items():
        if other_id == uid:
            continue

        if not other.get("profile") or other.get("banned"):
            continue

        if other_id in me.get("seen", []):
            continue

        profile = other["profile"]
        looking = me["profile"].get("looking", "any")

        if looking != "any" and profile.get("gender") != looking:
            continue

        candidates.append((other_id, other))

    if not candidates:
        await bot.send_message(chat_id, tr(uid, "no_more"))
        return

    candidates.sort(
        key=lambda item: (
            not is_vip(item[0]),
            random.random(),
        )
    )

    target, other = candidates[0]

    await send_profile(
        chat_id,
        other["profile"],
        profile_kb(uid, target),
        vip=is_vip(target),
    )


# ---------------------------------------------------------------- start and language

@dp.message(CommandStart())
async def start(message: Message, command: CommandObject):
    uid = str(message.from_user.id)
    user = get_user(uid)

    user["username"] = message.from_user.username

    if command.args and command.args.startswith("ref_"):
        referrer = command.args[4:]

        if (
            referrer.isdigit()
            and referrer != uid
            and not user.get("source")
            and not user.get("profile")
        ):
            user["source"] = referrer

    save_db()

    if user.get("banned"):
        await message.answer("You are banned.")
        return

    if not user.get("lang"):
        await message.answer(
            "Choose your language / Выбери язык / Ընտրեք լեզուն",
            reply_markup=lang_kb(),
        )
        return

    await message.answer(
        tr(uid, "menu"),
        reply_markup=menu_kb(uid),
    )


@dp.message(Command("menu"))
async def menu(message: Message, state: FSMContext):
    await state.clear()
    uid = message.from_user.id

    await message.answer(
        tr(uid, "menu"),
        reply_markup=menu_kb(uid),
    )


@dp.callback_query(F.data.startswith("lang:"))
async def language(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    lang = callback.data.split(":", 1)[1]

    if lang not in TEXTS:
        await callback.answer()
        return

    get_user(uid)["lang"] = lang
    save_db()

    await callback.message.answer(
        tr(uid, "lang_set"),
        reply_markup=menu_kb(uid),
    )

    await callback.answer()


# ---------------------------------------------------------------- moderation middleware

class BanMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")

        if user:
            record = db["users"].get(str(user.id))

            if record and record.get("banned"):
                if isinstance(event, Message):
                    await event.answer("You are banned.")
                elif isinstance(event, CallbackQuery):
                    await event.answer(
                        "You are banned.",
                        show_alert=True,
                    )
                return

        return await handler(event, data)


dp.message.middleware(BanMiddleware())
dp.callback_query.middleware(BanMiddleware())


# ---------------------------------------------------------------- admin commands

def parse_id(message):
    parts = (message.text or "").split()

    if len(parts) < 2 or not parts[1].isdigit():
        return None

    return parts[1]


@dp.message(Command("myid"))
async def my_id(message: Message):
    await message.answer(f"Your ID: {message.from_user.id}")


@dp.message(Command("reports"), F.from_user.id == ADMIN_ID)
async def admin_reports(message: Message):
    rows = []

    for uid, user in db["users"].items():
        reports = user.get("reports", [])

        if isinstance(reports, int):
            reports = []

        if reports:
            profile = user.get("profile") or {}

            rows.append(
                f"{uid} | {profile.get('name', '-')} | "
                f"{len(reports)} жалоб | "
                f"banned={user.get('banned', False)}"
            )

    await message.answer(
        "\n".join(rows[:50]) if rows else "Жалоб пока нет."
    )


@dp.message(Command("view"), F.from_user.id == ADMIN_ID)
async def admin_view(message: Message):
    uid = parse_id(message)

    if not uid or uid not in db["users"]:
        await message.answer("Использование: /view USER_ID")
        return

    profile = db["users"][uid].get("profile")

    if not profile:
        await message.answer("Анкета не найдена.")
        return

    await send_profile(
        message.chat.id,
        profile,
        vip=is_vip(uid),
    )


@dp.message(Command("ban"), F.from_user.id == ADMIN_ID)
async def admin_ban(message: Message):
    uid = parse_id(message)

    if not uid:
        await message.answer("Использование: /ban USER_ID")
        return

    user = get_user(uid)
    user["banned"] = True
    save_db()

    await message.answer(f"Пользователь {uid} заблокирован.")


@dp.message(Command("unban"), F.from_user.id == ADMIN_ID)
async def admin_unban(message: Message):
    uid = parse_id(message)

    if not uid:
        await message.answer("Использование: /unban USER_ID")
        return

    user = get_user(uid)
    user["banned"] = False
    save_db()

    await message.answer(f"Пользователь {uid} разблокирован.")


# ---------------------------------------------------------------- PostgreSQL backups

async def make_backup():
    if pool is None:
        return

    snapshot = copy.deepcopy(db)

    async with pool.acquire() as conn:
        await conn.execute(
            "INSERT INTO jigyaro_backups (data) VALUES ($1::jsonb)",
            json.dumps(snapshot, ensure_ascii=False),
        )

        await conn.execute(
            """
            DELETE FROM jigyaro_backups
            WHERE id NOT IN (
                SELECT id FROM jigyaro_backups
                ORDER BY created_at DESC
                LIMIT $1
            )
            """,
            BACKUPS_KEEP,
        )


async def backup_loop():
    while True:
        await asyncio.sleep(BACKUP_EVERY_HOURS * 3600)

        try:
            await make_backup()
            logging.info("Automatic database backup completed")
        except Exception:
            logging.exception("Automatic database backup failed")


@dp.message(Command("backup"), F.from_user.id == ADMIN_ID)
async def admin_backup(message: Message):
    try:
        await make_backup()
        await message.answer("PostgreSQL backup created.")
    except Exception as e:
        logging.exception("Backup failed")
        await message.answer(f"Ошибка резервной копии: {e}")


@dp.message(Command("stats"), F.from_user.id == ADMIN_ID)
async def admin_stats(message: Message):
    users = len(db["users"])

    profiles = sum(
        1 for user in db["users"].values()
        if user.get("profile")
    )

    banned = sum(
        1 for user in db["users"].values()
        if user.get("banned")
    )

    payments = len(db.get("payments", []))

    await message.answer(
        f"Пользователей: {users}\n"
        f"Анкет: {profiles}\n"
        f"Заблокировано: {banned}\n"
        f"Платежей: {payments}"
    )


@dp.message(Command("find"), F.from_user.id == ADMIN_ID)
async def admin_find(message: Message):
    parts = (message.text or "").split(maxsplit=1)

    if len(parts) < 2:
        await message.answer("Использование: /find TEXT")
        return

    query = parts[1].lower()
    rows = []

    for uid, user in db["users"].items():
        username = (user.get("username") or "").lower()
        profile = user.get("profile") or {}
        name = str(profile.get("name") or "").lower()

        if query in username or query in name:
            rows.append(
                f"{uid} | @{user.get('username') or '-'} | "
                f"{profile.get('name') or '-'}"
            )

    await message.answer(
        "\n".join(rows[:20]) if rows else "Никого не нашёл."
    )


@dp.message(Command("dbinfo"), F.from_user.id == ADMIN_ID)
async def admin_dbinfo(message: Message):
    users = len(db["users"])

    profiles = sum(
        1 for user in db["users"].values()
        if user.get("profile")
    )

    await message.answer(
        "Хранилище: PostgreSQL\n"
        f"Пользователей: {users}\n"
        f"Анкет: {profiles}\n"
        f"Время запуска: "
        f"{time.strftime('%d.%m %H:%M:%S', time.localtime(BOOT_TIME))}"
    )


# ---------------------------------------------------------------- menu buttons

@dp.message(btn("btn_create"))
async def create(message: Message, state: FSMContext):
    uid = message.from_user.id

    await state.clear()
    await state.set_state(Anketa.name)

    await message.answer(
        tr(uid, "ask_name"),
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(btn("btn_browse"))
async def browse(message: Message, state: FSMContext):
    await state.clear()
    await send_next(message.chat.id, message.from_user.id)


@dp.message(btn("btn_my"))
async def my_profile(message: Message, state: FSMContext):
    await state.clear()
    uid = str(message.from_user.id)
    profile = get_user(uid).get("profile")

    if not profile:
        await message.answer(tr(uid, "no_profile"))
        return

    await send_profile(
        message.chat.id,
        profile,
        vip=is_vip(uid),
    )


@dp.message(btn("btn_delete"))
async def delete_profile(message: Message, state: FSMContext):
    await state.clear()
    uid = str(message.from_user.id)
    user = get_user(uid)

    if not user.get("profile"):
        await message.answer(tr(uid, "no_profile"))
        return

    user["profile"] = None
    user["likes"] = []
    user["seen"] = []

    save_db()

    await message.answer(
        tr(uid, "deleted"),
        reply_markup=menu_kb(uid),
    )

# ---------------------------------------------------------------- VIP system

@dp.message(btn("btn_vip"))
async def vip_menu(message: Message):
    uid = str(message.from_user.id)
    user = get_user(uid)

    if is_vip(uid):
        await message.answer(
            tr(uid, "vip_active").format(
                date=fmt_date(user["vip_until"])
            ),
            reply_markup=plans_kb(uid),
        )
    else:
        await message.answer(
            tr(uid, "vip_description"),
            reply_markup=plans_kb(uid),
        )


@dp.callback_query(F.data.startswith("buy:"))
async def buy_plan(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    plan_id = callback.data.split(":", 1)[1]

    plan = VIP_PLANS.get(plan_id)

    if not plan:
        await callback.answer(
            tr(uid, "invalid_plan"),
            show_alert=True,
        )
        return

    try:
        await bot.send_invoice(
            chat_id=callback.message.chat.id,
            title=plan["title"],
            description=plan["description"],
            payload=f"vip:{uid}:{plan_id}",
            provider_token="",
            currency="XTR",
            prices=[
                LabeledPrice(
                    label=plan["title"],
                    amount=plan["price"],
                )
            ],
        )

        await callback.answer()

    except Exception:
        logging.exception("Could not create Telegram Stars invoice")
        await callback.answer(
            tr(uid, "payment_error"),
            show_alert=True,
        )


@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    try:
        parts = query.invoice_payload.split(":")

        if len(parts) != 3 or parts[0] != "vip":
            await query.answer(
                ok=False,
                error_message="Invalid payment payload.",
            )
            return

        uid, plan_id = parts[1], parts[2]

        if str(query.from_user.id) != uid:
            await query.answer(
                ok=False,
                error_message="Payment user mismatch.",
            )
            return

        if plan_id not in VIP_PLANS:
            await query.answer(
                ok=False,
                error_message="Unknown plan.",
            )
            return

        await query.answer(ok=True)

    except Exception:
        logging.exception("Pre-checkout validation failed")
        await query.answer(
            ok=False,
            error_message="Payment validation failed.",
        )


@dp.message(F.successful_payment)
async def paid(message: Message):
    uid = str(message.from_user.id)
    payment = message.successful_payment

    try:
        parts = payment.invoice_payload.split(":")

        if len(parts) != 3 or parts[0] != "vip":
            await message.answer(tr(uid, "payment_error"))
            return

        payload_uid, plan_id = parts[1], parts[2]

        if payload_uid != uid or plan_id not in VIP_PLANS:
            await message.answer(tr(uid, "payment_error"))
            return

        charge_id = payment.telegram_payment_charge_id

        payments = db.setdefault("payments", [])

        if any(
            isinstance(item, dict)
            and item.get("charge_id") == charge_id
            for item in payments
        ):
            await message.answer(tr(uid, "payment_success"))
            return

        plan = VIP_PLANS[plan_id]
        user = get_user(uid)

        user["vip_until"] = max(
            user.get("vip_until", 0),
            time.time(),
        ) + plan["days"] * 86400

        payments.append({
            "charge_id": charge_id,
            "user_id": uid,
            "plan_id": plan_id,
            "amount": payment.total_amount,
            "currency": payment.currency,
            "created_at": int(time.time()),
        })

        save_db()

        await message.answer(
            tr(uid, "payment_success"),
            reply_markup=menu_kb(uid),
        )

    except Exception:
        logging.exception("Payment processing failed")
        await message.answer(tr(uid, "payment_error"))


@dp.message(Command("paysupport"))
async def paysupport(message: Message):
    uid = str(message.from_user.id)

    await message.answer(
        tr(uid, "payment_support").format(
            contact=PAY_CONTACT
        )
    )


@dp.message(Command("refund"), F.from_user.id == ADMIN_ID)
async def admin_refund(message: Message):
    parts = (message.text or "").split(maxsplit=1)

    if len(parts) < 2:
        await message.answer(
            "Использование: /refund TELEGRAM_PAYMENT_CHARGE_ID"
        )
        return

    charge_id = parts[1]
    payments = db.setdefault("payments", [])

    payment = next(
        (
            item for item in payments
            if isinstance(item, dict)
            and item.get("charge_id") == charge_id
        ),
        None,
    )

    if not payment:
        await message.answer("Платёж не найден.")
        return

    try:
        await bot.refund_star_payment(
            user_id=int(payment["user_id"]),
            telegram_payment_charge_id=charge_id,
        )

        payment["refunded"] = True
        payment["refunded_at"] = int(time.time())

        user = get_user(payment["user_id"])
        user["vip_until"] = 0

        save_db()

        await message.answer("Возврат выполнен.")

        try:
            await bot.send_message(
                int(payment["user_id"]),
                tr(payment["user_id"], "payment_refunded"),
            )
        except Exception:
            logging.exception("Refund notification failed")

    except Exception:
        logging.exception("Refund failed")
        await message.answer("Не удалось выполнить возврат.")


# ---------------------------------------------------------------- referrals

@dp.message(btn("btn_invite"))
async def invite(message: Message):
    uid = str(message.from_user.id)
    user = get_user(uid)

    bot_info = await bot.get_me()
    link = f"https://t.me/{bot_info.username}?start=ref_{uid}"
    count = user.get("ref_count", 0)

    await message.answer(
        tr(uid, "invite_text").format(
            days=REF_DAYS,
            link=link,
            n=count,
        ),
        disable_web_page_preview=True,
    )


# ---------------------------------------------------------------- search preferences

@dp.message(btn("btn_search"))
async def search_menu(message: Message):
    uid = str(message.from_user.id)

    await message.answer(
        tr(uid, "search_description"),
        reply_markup=search_kb(uid),
    )


@dp.callback_query(F.data == "set_looking")
async def set_looking(callback: CallbackQuery):
    uid = str(callback.from_user.id)

    await callback.message.answer(
        tr(uid, "choose_looking"),
        reply_markup=looking_kb(uid),
    )

    await callback.answer()


@dp.callback_query(F.data.startswith("looking:"))
async def looking_choice(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    value = callback.data.split(":", 1)[1]

    if value not in {"male", "female", "any"}:
        await callback.answer()
        return

    user = get_user(uid)

    if not user.get("profile"):
        await callback.answer(
            tr(uid, "need_profile"),
            show_alert=True,
        )
        return

    user["profile"]["looking"] = value
    save_db()

    await callback.message.answer(
        tr(uid, "looking_saved"),
        reply_markup=menu_kb(uid),
    )

    await callback.answer()


# ---------------------------------------------------------------- likes

@dp.message(btn("btn_likes"))
async def who_liked(message: Message):
    uid = str(message.from_user.id)
    user = get_user(uid)

    found = []

    for other_id, other in db["users"].items():
        if other_id == uid:
            continue

        if not other.get("profile") or other.get("banned"):
            continue

        if uid in other.get("likes", []):
            if other_id not in user.get("likes", []):
                found.append((other_id, other))

    if not found:
        await message.answer(tr(uid, "no_likes"))
        return

    await message.answer(
        tr(uid, "likes_found").format(n=len(found))
    )

    for other_id, other in found[:20]:
        await send_profile(
            message.chat.id,
            other["profile"],
            profile_kb(uid, other_id),
            vip=is_vip(other_id),
        )


@dp.callback_query(F.data.startswith("like:"))
async def like_profile(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    target_id = callback.data.split(":", 1)[1]

    if target_id == uid:
        await callback.answer()
        return

    user = get_user(uid)
    target = db["users"].get(target_id)

    if not target or not target.get("profile"):
        await callback.answer(
            tr(uid, "profile_unavailable"),
            show_alert=True,
        )
        return

    likes = user.setdefault("likes", [])

    if target_id not in likes:
        likes.append(target_id)
        save_db()

    target_likes = target.setdefault("likes", [])

    if uid in target_likes:
        try:
            await bot.send_message(
                int(target_id),
                tr(target_id, "mutual_like"),
            )
            await bot.send_message(
                int(uid),
                tr(uid, "mutual_like"),
            )
        except Exception:
            logging.exception("Could not send mutual like notification")

    await callback.answer(tr(uid, "liked"))


@dp.callback_query(F.data.startswith("skip:"))
async def skip_profile(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    target_id = callback.data.split(":", 1)[1]

    user = get_user(uid)
    seen = user.setdefault("seen", [])

    if target_id not in seen:
        seen.append(target_id)
        save_db()

    await callback.answer()

    await send_next(
        callback.message.chat.id,
        uid,
    )


# ---------------------------------------------------------------- like message

@dp.callback_query(F.data.startswith("message:"))
async def start_like_message(callback: CallbackQuery, state: FSMContext):
    uid = str(callback.from_user.id)
    target_id = callback.data.split(":", 1)[1]

    target = db["users"].get(target_id)

    if not target or not target.get("profile"):
        await callback.answer(
            tr(uid, "profile_unavailable"),
            show_alert=True,
        )
        return

    await state.clear()
    await state.update_data(target_id=target_id)
    await state.set_state(LikeMessage.text)

    await callback.message.answer(
        tr(uid, "write_like_message").format(
            limit=MAX_LIKE_MSG
        ),
        reply_markup=ReplyKeyboardRemove(),
    )

    await callback.answer()


@dp.message(LikeMessage.text)
async def like_message_text(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    data = await state.get_data()
    target_id = str(data.get("target_id", ""))

    target = db["users"].get(target_id)

    if not target or not target.get("profile"):
        await state.clear()
        await message.answer(tr(uid, "profile_unavailable"))
        return

    text_value = (message.text or "").strip()

    if not text_value:
        await message.answer(tr(uid, "empty_message"))
        return

    if len(text_value) > MAX_LIKE_MSG:
        await message.answer(
            tr(uid, "message_too_long").format(
                limit=MAX_LIKE_MSG
            )
        )
        return

    try:
        await bot.send_message(
            int(target_id),
            tr(target_id, "received_like_message").format(
                name=get_user(uid).get("profile", {}).get("name", "-"),
                text=text_value,
            ),
            reply_markup=profile_kb(target_id, uid),
        )

        user = get_user(uid)
        likes = user.setdefault("likes", [])

        if target_id not in likes:
            likes.append(target_id)

        save_db()

        await state.clear()

        await message.answer(
            tr(uid, "message_sent"),
            reply_markup=menu_kb(uid),
        )

    except Exception:
        logging.exception("Could not send like message")
        await message.answer(tr(uid, "message_send_error"))


# ---------------------------------------------------------------- reports

@dp.callback_query(F.data.startswith("report:"))
async def report_profile(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    target_id = callback.data.split(":", 1)[1]

    if uid == target_id:
        await callback.answer()
        return

    target = db["users"].get(target_id)

    if not target or not target.get("profile"):
        await callback.answer(
            tr(uid, "profile_unavailable"),
            show_alert=True,
        )
        return

    reports = target.get("reports", [])

    if not isinstance(reports, list):
        reports = []

    target["reports"] = reports

    if uid in reports:
        await callback.answer(
            tr(uid, "already_reported"),
            show_alert=True,
        )
        return

    reports.append(uid)
    save_db()

    await callback.answer(
        tr(uid, "report_sent"),
        show_alert=True,
    )

    if len(reports) >= REPORTS_TO_HIDE:
        logging.warning(
            "Profile %s reached report threshold: %s",
            target_id,
            len(reports),
        )

# ---------------------------------------------------------------- missing English translations

TEXTS["en"].update({
    "vip_description": "Get VIP access and additional features.",
    "vip_active": "VIP is active until {date}.",
    "invalid_plan": "This plan is unavailable.",
    "payment_error": "Payment processing error. Please contact support.",
    "payment_success": "Payment successful. VIP access has been activated.",
    "payment_support": "Payment support and refunds: {contact}.",
    "payment_refunded": "Your payment has been refunded.",
    "ref_reward": "Your referral registered. You received {days} days of VIP!",
    "need_profile": "Create your profile first.",
    "no_profile": "You don't have a profile yet.",
    "deleted": "Your profile has been deleted.",
    "no_more": "There are no more profiles to show right now.",
    "search_description": "Choose who you want to meet.",
    "choose_looking": "Who would you like to meet?",
    "looking_saved": "Your search preferences have been saved.",
    "no_likes": "You don't have any new likes.",
    "likes_found": "You have {n} new likes.",
    "profile_unavailable": "This profile is no longer available.",
    "liked": "Like sent.",
    "mutual_like": "It's a match! You both liked each other.",
    "write_like_message": "Write a message. Maximum length: {limit} characters.",
    "empty_message": "The message cannot be empty.",
    "message_too_long": "Your message is too long. Maximum: {limit} characters.",
    "received_like_message": "You received a message from {name}:\n\n{text}",
    "message_sent": "Message sent.",
    "message_send_error": "Couldn't send the message. Please try again.",
    "already_reported": "You have already reported this profile.",
    "report_sent": "Your report has been submitted.",
    "ask_name": "What's your name?",
    "ask_age": "How old are you?",
    "ask_gender": "Choose your gender.",
    "ask_city": "Which city do you live in?",
    "ask_about": "Tell us a little about yourself.",
    "ask_photo": "Send a photo for your profile.",
    "photo_limit": "You can add up to {limit} photos.",
    "send_photo_or_done": "Send a photo or press Done.",
    "profile_created": "Your profile has been created.",
    "invalid_age": "Enter a valid age.",
    "invalid_name": "Enter a valid name.",
    "invalid_city": "Enter a valid city.",
    "invalid_about": "Your description is too long.",
    "need_photo": "Please send at least one photo.",
    "btn_done": "Done",
    "lang_set": "Language saved.",
})


# ---------------------------------------------------------------- profile creation

@dp.message(Anketa.name)
async def anketa_name(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    name = (message.text or "").strip()

    if not name or len(name) > MAX_NAME:
        await message.answer(tr(uid, "invalid_name"))
        return

    await state.update_data(name=name)
    await state.set_state(Anketa.age)

    await message.answer(tr(uid, "ask_age"))


@dp.message(Anketa.age)
async def anketa_age(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    value = (message.text or "").strip()

    if not value.isdigit():
        await message.answer(tr(uid, "invalid_age"))
        return

    age = int(value)

    if age < MIN_AGE or age > MAX_AGE:
        await message.answer(tr(uid, "invalid_age"))
        return

    await state.update_data(age=age)
    await state.set_state(Anketa.gender)

    await message.answer(
        tr(uid, "ask_gender"),
        reply_markup=gender_kb(uid),
    )


@dp.callback_query(Anketa.gender, F.data.startswith("gender:"))
async def anketa_gender(callback: CallbackQuery, state: FSMContext):
    uid = str(callback.from_user.id)
    gender = callback.data.split(":", 1)[1]

    if gender not in {"male", "female"}:
        await callback.answer()
        return

    await state.update_data(gender=gender)
    await state.set_state(Anketa.city)

    await callback.message.answer(
        tr(uid, "ask_city"),
        reply_markup=ReplyKeyboardRemove(),
    )

    await callback.answer()


@dp.message(Anketa.city)
async def anketa_city(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    city = (message.text or "").strip()

    if not city or len(city) > MAX_CITY:
        await message.answer(tr(uid, "invalid_city"))
        return

    await state.update_data(city=city)
    await state.set_state(Anketa.about)

    await message.answer(tr(uid, "ask_about"))


@dp.message(Anketa.about)
async def anketa_about(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    about = (message.text or "").strip()

    if len(about) > MAX_ABOUT:
        await message.answer(tr(uid, "invalid_about"))
        return

    await state.update_data(about=about)
    await state.update_data(photos=[])
    await state.set_state(Anketa.photo)

    await message.answer(
        tr(uid, "ask_photo"),
        reply_markup=done_kb(uid),
    )


@dp.message(Anketa.photo, F.photo)
async def anketa_photo(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    data = await state.get_data()
    photos = data.get("photos", [])

    if len(photos) >= MAX_PHOTOS:
        await message.answer(
            tr(uid, "photo_limit").format(limit=MAX_PHOTOS)
        )
        return

    photos.append(message.photo[-1].file_id)

    await state.update_data(photos=photos)

    await message.answer(
        tr(uid, "photo_limit").format(limit=MAX_PHOTOS)
    )


@dp.message(Anketa.photo, btn("btn_done"))
async def anketa_done(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    data = await state.get_data()

    if not data.get("photos"):
        await message.answer(tr(uid, "need_photo"))
        return

    await finish_profile(message, state, data)


@dp.message(Anketa.photo)
async def anketa_bad_photo(message: Message):
    uid = str(message.from_user.id)

    await message.answer(tr(uid, "send_photo_or_done"))


async def finish_profile(
    message: Message,
    state: FSMContext,
    data: dict,
):
    uid = str(message.from_user.id)
    user = get_user(uid)

    user["profile"] = {
        "id": uid,
        "name": data["name"],
        "age": data["age"],
        "gender": data["gender"],
        "city": data["city"],
        "about": data.get("about", ""),
        "photos": data.get("photos", []),
        "looking": user.get("profile", {}).get(
            "looking",
            "any",
        ),
        "created_at": int(time.time()),
    }

    user.setdefault("likes", [])
    user.setdefault("seen", [])
    user.setdefault("ref_count", 0)
    user.setdefault("ref_rewarded", False)

    reports = user.get("reports", [])

    if not isinstance(reports, list):
        reports = []

    user["reports"] = reports

    save_db()

    await reward_referrer(uid)

    await state.clear()

    await message.answer(
        tr(uid, "profile_created"),
        reply_markup=menu_kb(uid),
    )


# ---------------------------------------------------------------- profile actions

@dp.callback_query(F.data == "next")
async def next_profile(callback: CallbackQuery):
    uid = str(callback.from_user.id)

    await callback.answer()

    await send_next(
        callback.message.chat.id,
        uid,
    )


@dp.callback_query(F.data == "my_profile")
async def callback_my_profile(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    profile = get_user(uid).get("profile")

    if not profile:
        await callback.answer(
            tr(uid, "no_profile"),
            show_alert=True,
        )
        return

    await send_profile(
        callback.message.chat.id,
        profile,
        vip=is_vip(uid),
    )

    await callback.answer()


# ---------------------------------------------------------------- startup

BOOT_TIME = time.time()


async def main():
    global pool

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    try:
        await init_db()

        logging.info("Database initialized")

        backup_task = asyncio.create_task(backup_loop())

        try:
            logging.info("Jigyaro bot is starting")

            await dp.start_polling(bot)

        finally:
            backup_task.cancel()

            try:
                await backup_task
            except asyncio.CancelledError:
                pass

    except Exception:
        logging.exception("Fatal application error")
        raise

    finally:
        if pool is not None:
            await pool.close()

        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
