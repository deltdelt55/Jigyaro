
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
    "d1": {"days": 1, "price": 9, "title": "VIP 1 day", "description": "VIP access for 1 day"},
    "d3": {"days": 3, "price": 19, "title": "VIP 3 days", "description": "VIP access for 3 days"},
    "d7": {"days": 7, "price": 34, "title": "VIP 7 days", "description": "VIP access for 7 days"},
    "d30": {"days": 30, "price": 59, "title": "VIP 30 days", "description": "VIP access for 30 days"},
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
            "reports": 0,
            "banned": False,
            "vip_until": 0,
            "likes_day": "",
            "likes_today": 0,
            "joined": time.time(),
            "source": None,
        }
    user = db["users"][uid]
    user.setdefault("seen", [])
    user.setdefault("likes", [])
    user.setdefault("reports", 0)
    user.setdefault("banned", False)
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
        return f'<a href="https://t.me/{html.escape(username)}">{html.escape(name)}</a>'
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

    messages = await bot.send_media_group(chat_id, media)
    if reply_markup:
        await bot.send_message(
            chat_id,
            " ",
            reply_markup=reply_markup,
        )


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

    count = parent.get("ref_count", 0)
    if count >= REF_MAX:
        return

    parent["ref_count"] = count + 1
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
    uid = message.from_user.id
    user = get_user(uid)

    user["username"] = message.from_user.username

    if command.args and command.args.startswith("ref_"):
        referrer = command.args[4:]
        if referrer.isdigit() and referrer != str(uid):
            if not user.get("source") and not user.get("profile"):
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
    uid = callback.from_user.id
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
                    await event.answer("You are banned.", show_alert=True)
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
        reports = user.get("reports", 0)
        if reports:
            profile = user.get("profile") or {}
            rows.append(
                f"{uid} | {profile.get('name', '-')} | "
                f"{reports} жалоб | banned={user.get('banned', False)}"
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
    uid = message.from_user.id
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
    uid = message.from_user.id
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


# ---------------------------------------------------------------- VIP helpers


def is_vip(uid):
    return get_user(uid).get("vip_until", 0) > time.time()


def fmt_date(timestamp):
    return time.strftime("%d.%m.%Y", time.localtime(timestamp))


def photo_limit(uid):
    return MAX_PHOTOS_VIP if is_vip(uid) else MAX_PHOTOS


def plan_label(uid, key):
    days, price = PLANS[key]
    base_days, base_price = PLANS["d1"]

    label = tr(uid, "plan_label").format(
        days=days,
        price=price,
    )

    saving = round(
        (1 - (price / days) / (base_price / base_days)) * 100
    )

    if saving > 0:
        label += f" (−{saving}%)"

    return label


def plans_kb(uid):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=plan_label(uid, key),
                    callback_data="buy:" + key,
                )
            ]
            for key in PLANS
        ]
    )


def parse_payload(payload):
    parts = payload.split(":")

    if len(parts) == 3 and parts[0] == "vip":
        return parts[1], parts[2]

    if len(parts) == 2 and parts[0] == "vip":
        return "d30", parts[1]

    return None, None

# ---------------------------------------------------------------- VIP, referrals, search, likes, profile creation


@dp.message(btn("btn_vip"))
async def vip_menu(message: Message):
    uid = str(message.from_user.id)
    user = get_user(uid)

    if is_vip(uid):
        await message.answer(
            f"{tr(uid, 'vip_active')}\n"
            f"{fmt_date(user.get('vip_until'))}",
            reply_markup=plans_kb(uid)
        )
    else:
        await message.answer(
            tr(uid, "vip_description"),
            reply_markup=plans_kb(uid)
        )


@dp.callback_query(F.data.startswith("buy:"))
async def buy_plan(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    plan_id = callback.data.split(":", 1)[1]

    if plan_id not in VIP_PLANS:
        await callback.answer(tr(uid, "error"), show_alert=True)
        return

    plan = VIP_PLANS[plan_id]

    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title=plan["title"],
        description=plan["description"],
        payload=f"vip:{plan_id}:{uid}",
        provider_token="",
        currency="XTR",
        prices=[
            LabeledPrice(
                label=plan["title"],
                amount=plan["price"]
            )
        ]
    )

    await callback.answer()


@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    uid = str(query.from_user.id)
    plan_id, payer_id = parse_payload(query.invoice_payload)

    if (
        plan_id not in VIP_PLANS
        or payer_id != uid
        or query.currency != "XTR"
        or query.total_amount != VIP_PLANS[plan_id]["price"]
        or get_user(uid).get("banned")
    ):
        await query.answer(
            ok=False,
            error_message=tr(uid, "payment_error")
        )
        return

    await query.answer(ok=True)


@dp.message(F.successful_payment)
async def paid(message: Message):
    uid = str(message.from_user.id)
    payment = message.successful_payment

    plan_id, payer_id = parse_payload(payment.invoice_payload)

    if (
        plan_id not in VIP_PLANS
        or payer_id != uid
        or payment.currency != "XTR"
        or payment.total_amount != VIP_PLANS[plan_id]["price"]
    ):
        await message.answer(tr(uid, "payment_error"))
        return

    user = get_user(uid)
    plan = VIP_PLANS[plan_id]

    now = int(time.time())
    current_until = user.get("vip_until", 0)

    if current_until > now:
        start_from = current_until
    else:
        start_from = now

    user["vip_until"] = start_from + plan["days"] * 86400

    db.setdefault("payments", []).append({
        "user_id": uid,
        "plan": plan_id,
        "amount": payment.total_amount,
        "currency": payment.currency,
        "telegram_payment_charge_id": payment.telegram_payment_charge_id,
        "provider_payment_charge_id": payment.provider_payment_charge_id,
        "date": now
    })

    save_db()

    await message.answer(
        f"{tr(uid, 'payment_success')}\n"
        f"{fmt_date(user['vip_until'])}",
        reply_markup=menu_kb(uid)
    )


@dp.message(Command("paysupport"))
async def paysupport(message: Message):
    uid = str(message.from_user.id)
    await message.answer(tr(uid, "payment_support"))


@dp.message(Command("refund"), F.from_user.id == ADMIN_ID)
async def admin_refund(message: Message):
    uid = parse_id(message)

    if uid is None:
        await message.answer("Использование: /refund USER_ID")
        return

    payments = [
        p for p in db.get("payments", [])
        if p.get("user_id") == str(uid)
        and not p.get("refunded")
    ]

    if not payments:
        await message.answer("Не найден неоплаченный платёж.")
        return

    payment = payments[-1]

    try:
        await bot.refund_star_payment(
            user_id=int(uid),
            telegram_payment_charge_id=payment[
                "telegram_payment_charge_id"
            ]
        )
    except Exception as e:
        logging.exception("Refund failed")
        await message.answer(f"Ошибка возврата: {e}")
        return

    payment["refunded"] = True

    user = get_user(uid)
    user["vip_until"] = 0

    save_db()

    await message.answer(f"Возврат выполнен для {uid}.")

    try:
        await bot.send_message(
            int(uid),
            tr(uid, "payment_refunded")
        )
    except Exception:
        pass


@dp.message(btn("btn_invite"))
async def invite(message: Message):
    uid = str(message.from_user.id)
    me = await bot.get_me()

    link = f"https://t.me/{me.username}?start=ref_{uid}"

    user = get_user(uid)
    referrals = len(user.get("referrals", []))

    await message.answer(
        f"{tr(uid, 'invite_text')}\n\n"
        f"{link}\n\n"
        f"{tr(uid, 'referrals_count')}: {referrals}",
        disable_web_page_preview=True
    )


@dp.message(btn("btn_search"))
async def search_menu(message: Message):
    uid = str(message.from_user.id)

    if not is_vip(uid):
        await message.answer(
            tr(uid, "vip_search_only"),
            reply_markup=plans_kb(uid)
        )
        return

    await message.answer(
        tr(uid, "search_instruction"),
        reply_markup=menu_kb(uid)
    )


@dp.message(btn("btn_likes"))
async def who_liked(message: Message):
    uid = str(message.from_user.id)
    user = get_user(uid)

    if not is_vip(uid):
        await message.answer(
            tr(uid, "likes_vip_only"),
            reply_markup=plans_kb(uid)
        )
        return

    likers = []

    for other_id, other in db.get("users", {}).items():
        if other_id == uid:
            continue

        if other.get("banned") or not other.get("profile"):
            continue

        if uid in other.get("likes", []) and other_id not in user.get("likes", []):
            likers.append(other["profile"])

    if not likers:
        await message.answer(tr(uid, "no_likes"))
        return

    await message.answer(
        f"{tr(uid, 'who_liked_title')}: {len(likers)}"
    )

    for profile in likers[:10]:
        await send_profile(
            message.chat.id,
            profile,
            reply_markup=profile_kb(profile["id"], uid),
            vip=True
        )


@dp.callback_query(F.data.regexp(r"^msg:\d+$"))
async def like_with_message(callback: CallbackQuery, state: FSMContext):
    uid = str(callback.from_user.id)
    target_id = callback.data.split(":")[1]

    if target_id not in db.get("users", {}):
        await callback.answer(tr(uid, "user_not_found"), show_alert=True)
        return

    await state.update_data(
        target_id=target_id,
        original_message_id=callback.message.message_id
    )

    await state.set_state(LikeMessage.waiting)

    await callback.message.answer(tr(uid, "write_like_message"))
    await callback.answer()


@dp.message(LikeMessage.waiting)
async def like_message_text(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    data = await state.get_data()
    target_id = data.get("target_id")

    if not target_id or target_id not in db.get("users", {}):
        await state.clear()
        await message.answer(tr(uid, "user_not_found"))
        return

    text = (message.text or "").strip()

    if not text:
        await message.answer(tr(uid, "text_only"))
        return

    if len(text) > 500:
        await message.answer(tr(uid, "text_too_long"))
        return

    user = get_user(uid)
    target = get_user(target_id)

    if target.get("banned") or not target.get("profile"):
        await state.clear()
        await message.answer(tr(uid, "user_not_found"))
        return

    today = time.strftime("%Y-%m-%d", time.gmtime())

    if user.get("message_day") != today:
        user["message_day"] = today
        user["messages_today"] = 0

    limit = VIP_LIMITS["messages"] if is_vip(uid) else FREE_LIMITS["messages"]

    if user.get("messages_today", 0) >= limit:
        await message.answer(tr(uid, "daily_message_limit"))
        return

    user["messages_today"] = user.get("messages_today", 0) + 1

    target.setdefault("seen", [])
    target.setdefault("likes", [])

    if uid not in target["seen"]:
        target["seen"].append(uid)

    if uid not in user.setdefault("likes", []):
        user["likes"].append(uid)

    save_db()

    sender_profile = user.get("profile")

    try:
        await bot.send_message(
            int(target_id),
            f"{tr(target_id, 'new_like_message')}\n\n"
            f"{text}",
            reply_markup=profile_kb(uid, target_id)
        )

        if sender_profile:
            await send_profile(
                int(target_id),
                sender_profile,
                vip=True
            )
    except Exception:
        pass

    if uid in target.get("likes", []):
        try:
            await bot.send_message(
                int(uid),
                tr(uid, "match_found")
            )
            await bot.send_message(
                int(target_id),
                tr(target_id, "match_found")
            )

            await bot.send_message(
                int(uid),
                contact_text(target_id)
            )
            await bot.send_message(
                int(target_id),
                contact_text(uid)
            )
        except Exception:
            pass

    original_id = data.get("original_message_id")

    if original_id:
        try:
            await bot.edit_message_reply_markup(
                chat_id=message.chat.id,
                message_id=original_id,
                reply_markup=None
            )
        except Exception:
            pass

    await state.clear()
    await message.answer(tr(uid, "message_sent"), reply_markup=menu_kb(uid))
    await send_next(message.chat.id, uid)


@dp.callback_query(F.data == "set_looking")
async def set_looking_start(callback: CallbackQuery, state: FSMContext):
    uid = str(callback.from_user.id)

    await state.set_state(SetLooking.looking)
    await callback.message.answer(
        tr(uid, "choose_looking"),
        reply_markup=looking_kb(uid)
    )
    await callback.answer()


@dp.message(SetLooking.looking)
async def set_looking_finish(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    choice = match_choice(message.text, LOOKING_KEYS)

    if not choice:
        await message.answer(tr(uid, "choose_option"))
        return

    user = get_user(uid)

    if not user.get("profile"):
        await state.clear()
        await message.answer(tr(uid, "profile_not_found"))
        return

    user["profile"]["looking"] = choice
    save_db()

    await state.clear()

    await message.answer(
        tr(uid, "looking_updated"),
        reply_markup=menu_kb(uid)
    )


# ---------------------------------------------------------------- анкета


async def finish_profile(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    data = await state.get_data()

    profile = {
        "id": uid,
        "name": data["name"],
        "age": data["age"],
        "gender": data["gender"],
        "looking": data["looking"],
        "city": data["city"],
        "about": data["about"],
        "photos": data.get("photos", [])
    }

    user = get_user(uid)
    user["profile"] = profile
    user.setdefault("likes", [])
    user.setdefault("seen", [])
    user.setdefault("reports", [])

    save_db()
    await state.clear()

    await message.answer(
        tr(uid, "profile_created"),
        reply_markup=menu_kb(uid)
    )

    await send_profile(
        message.chat.id,
        profile,
        vip=is_vip(uid)
    )


@dp.message(Anketa.name)
async def anketa_name(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    name = (message.text or "").strip()

    if not name or len(name) > 30:
        await message.answer(tr(uid, "invalid_name"))
        return

    await state.update_data(name=name)
    await state.set_state(Anketa.age)

    await message.answer(tr(uid, "enter_age"))


@dp.message(Anketa.age)
async def anketa_age(message: Message, state: FSMContext):
    uid = str(message.from_user.id)

    try:
        age = int((message.text or "").strip())
    except ValueError:
        await message.answer(tr(uid, "invalid_age"))
        return

    if age < MIN_AGE or age > 99:
        await message.answer(
            f"{tr(uid, 'age_minimum')} {MIN_AGE}"
        )
        return

    await state.update_data(age=age)
    await state.set_state(Anketa.gender)

    await message.answer(
        tr(uid, "choose_gender"),
        reply_markup=gender_kb(uid)
    )


@dp.message(Anketa.gender)
async def anketa_gender(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    choice = match_choice(message.text, GENDER_KEYS)

    if not choice:
        await message.answer(tr(uid, "choose_option"))
        return

    await state.update_data(gender=choice)
    await state.set_state(Anketa.looking)

    await message.answer(
        tr(uid, "choose_looking"),
        reply_markup=looking_kb(uid)
    )


@dp.message(Anketa.looking)
async def anketa_looking(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    choice = match_choice(message.text, LOOKING_KEYS)

    if not choice:
        await message.answer(tr(uid, "choose_option"))
        return

    await state.update_data(looking=choice)
    await state.set_state(Anketa.city)

    await message.answer(tr(uid, "enter_city"))


@dp.message(Anketa.city)
async def anketa_city(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    city = (message.text or "").strip()

    if not city or len(city) > 60:
        await message.answer(tr(uid, "invalid_city"))
        return

    await state.update_data(city=city)
    await state.set_state(Anketa.about)

    await message.answer(tr(uid, "enter_about"))


@dp.message(Anketa.about)
async def anketa_about(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    about = (message.text or "").strip()

    if len(about) > 500:
        await message.answer(tr(uid, "about_too_long"))
        return

    await state.update_data(about=about, photos=[])
    await state.set_state(Anketa.photo)

    await message.answer(
        tr(uid, "send_photo"),
        reply_markup=cancel_kb(uid)
    )


@dp.message(Anketa.photo, F.photo)
async def anketa_photo(message: Message, state: FSMContext):
    uid = str(message.from_user.id)
    data = await state.get_data()
    photos = data.get("photos", [])

    limit = photo_limit(uid)

    if len(photos) >= limit:
        await message.answer(tr(uid, "photo_limit"))
        return

    photos.append(message.photo[-1].file_id)

    await state.update_data(photos=photos)

    await message.answer(
        f"{tr(uid, 'photo_added')} ({len(photos)}/{limit})",
        reply_markup=done_kb(uid)
    )


@dp.message(Anketa.photo, F.text == "Готово")
async def anketa_done_ru(message: Message, state: FSMContext):
    await finish_profile(message, state)


@dp.message(Anketa.photo, F.text == "Done")
async def anketa_done_en(message: Message, state: FSMContext):
    await finish_profile(message, state)


@dp.message(Anketa.photo, F.text == "Ավարտել")
async def anketa_done_hy(message: Message, state: FSMContext):
    await finish_profile(message, state)


@dp.message(Anketa.photo)
async def anketa_bad_photo(message: Message):
    uid = str(message.from_user.id)
    await message.answer(tr(uid, "send_photo_or_done"))


# ---------------------------------------------------------------- реакции на анкеты


@dp.callback_query(F.data.regexp(r"^(like|skip|report):\d+$"))
async def react(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    action, target_id = callback.data.split(":", 1)

    if target_id == uid:
        await callback.answer(tr(uid, "cannot_like_self"), show_alert=True)
        return

    user = get_user(uid)
    target = db.get("users", {}).get(target_id)

    if not target or target.get("banned") or not target.get("profile"):
        await callback.answer(tr(uid, "user_not_found"), show_alert=True)
        return

    today = time.strftime("%Y-%m-%d", time.gmtime())

    if user.get("like_day") != today:
        user["like_day"] = today
        user["likes_today"] = 0

    if action == "like":
        limit = VIP_LIMITS["likes"] if is_vip(uid) else FREE_LIMITS["likes"]

        if user.get("likes_today", 0) >= limit:
            await callback.answer(
                tr(uid, "daily_like_limit"),
                show_alert=True
            )
            return

        user["likes_today"] = user.get("likes_today", 0) + 1

        user.setdefault("likes", [])

        if target_id not in user["likes"]:
            user["likes"].append(target_id)

        target.setdefault("seen", [])

        if uid not in target["seen"]:
            target["seen"].append(uid)

        save_db()

        try:
            await bot.send_message(
                int(target_id),
                tr(target_id, "new_like")
            )
        except Exception:
            pass

        if uid in target.get("likes", []):
            try:
                await bot.send_message(
                    int(uid),
                    tr(uid, "match_found")
                )
                await bot.send_message(
                    int(target_id),
                    tr(target_id, "match_found")
                )

                await bot.send_message(
                    int(uid),
                    contact_text(target_id)
                )
                await bot.send_message(
                    int(target_id),
                    contact_text(uid)
                )
            except Exception:
                pass

        await callback.answer(tr(uid, "like_sent"))

    elif action == "skip":
        user.setdefault("seen", [])

        if target_id not in user["seen"]:
            user["seen"].append(target_id)

        save_db()
        await callback.answer()

    elif action == "report":
        target.setdefault("reports", [])
        target["reports"].append(uid)

        save_db()

        if ADMIN_ID:
            try:
                await bot.send_message(
                    ADMIN_ID,
                    f"Жалоба на пользователя: {target_id}\n"
                    f"Отправитель: {uid}\n"
                    f"Количество жалоб: {len(target['reports'])}"
                )
            except Exception:
                pass

        await callback.answer(tr(uid, "report_sent"))

    try:
        await callback.message.delete()
    except Exception:
        pass

    await send_next(callback.message.chat.id, uid)

# ---------------------------------------------------------------- запуск


async def main():
    await init_db()
    await bot.delete_webhook(drop_pending_updates=True)

    backup_task = asyncio.create_task(backup_loop())

    try:
        await dp.start_polling(bot)
    finally:
        backup_task.cancel()

        try:
            await backup_task
        except asyncio.CancelledError:
            pass

        await flush_db()

        if pool is not None:
            await pool.close()


if __name__ == "__main__":
    asyncio.run(main())
