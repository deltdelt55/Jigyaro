import asyncio
import html
import json
import logging
import os
import random
import shutil
import time

from dotenv import load_dotenv
from aiogram import BaseMiddleware, Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InputMediaPhoto,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    PreCheckoutQuery,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

logging.basicConfig(level=logging.INFO)
load_dotenv()
bot = Bot(token=os.getenv("BOT_TOKEN"))
dp = Dispatcher()

# ---------------------------------------------------------------- settings

DATA_DIR = os.getenv("DATA_DIR", ".")
FILE = os.path.join(DATA_DIR, "dating.json")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
MIN_AGE = 14
REPORTS_TO_HIDE = 5
MAX_PHOTOS = 5
MAX_NAME = 30
MAX_CITY = 30
MAX_ABOUT = 300

PLANS = {
    "d1": (1, 9),
    "d3": (3, 19),
    "d7": (7, 34),
    "d30": (30, 59),
}

FREE_LIKES_PER_DAY = 30
MAX_PHOTOS_VIP = 10
REF_DAYS = 3
REF_MAX = 20
MAX_LIKE_MSG = 200
FREE_LIKE_MSGS_PER_DAY = 3
VIP_LIKE_MSGS_PER_DAY = 20
PAY_CONTACT = os.getenv("PAY_CONTACT", "@your_contact")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")
BACKUP_EVERY_HOURS = 6
BOOT_TIME = time.time()
BACKUPS_KEEP = 40

# ---------------------------------------------------------------- texts

TEXTS = {
    "en": {
        "choose_lang": "🌐 Choose your language to get started!",
        "menu": "✨ Welcome! What would you like to do?",
        "btn_create": "📝 Create profile",
        "btn_browse": "👀 Browse profiles",
        "btn_my": "👤 My profile",
        "btn_delete": "🗑 Delete profile",
        "btn_lang": "🌐 Language",
        "ask_name": "👋 First things first — what should we call you?",
        "ask_age": "🎂 How old are you?",
        "age_bad": "⚠️ Please enter your age as a number.",
        "age_minor": "🔒 Sorry, this bot is only for people aged 14 and above.",
        "ask_city": "📍 Which city are you from?",
        "ask_gender": "🧑 Select your gender:",
        "g_male": "👨 Man",
        "g_female": "👩 Woman",
        "ask_looking": "💞 Who would you like to meet?",
        "l_male": "👨 Men",
        "l_female": "👩 Women",
        "l_any": "👥 Anyone",
        "use_buttons": "👇 Please choose one of the buttons below.",
        "ask_about": "💬 Tell us a little about yourself. What are you into?",
        "ask_photo": "📸 Send up to {max} photos, one at a time. When you're finished, tap «Done».",
        "btn_done": "✅ Done",
        "photo_added": "📸 Photo {n}/{max} added!",
        "need_photo": "📷 Please send at least one photo before continuing.",
        "too_long": "✂️ That's a bit too long! Maximum: {max} characters. Yours: {n}.",
        "photo_bad": "📷 Please send an actual photo.",
        "text_only": "✍️ Please send your answer as text.",
        "saved": "🎉 Your profile is ready! Good luck meeting someone new.",
        "no_profile": "👤 You don't have a profile yet.",
        "need_profile": "📝 Create your profile first to use this feature.",
        "no_more": "🔎 That's everyone for now! Come back later for new profiles.",
        "like": "❤️ Like",
        "skip": "➡️ Skip",
        "report": "🚩 Report",
        "match": "💘 It's a match! Say hi to ",
        "reported": "🚩 Thanks. Your report has been received.",
        "deleted": "🗑 Your profile has been deleted.",
        "lang_set": "✅ Language updated!",
        "btn_invite": "🎁 Invite a friend",
        "invite_text": "🎁 Invite friends and earn +{days} VIP days for every friend who creates a profile!\n\n🔗 Your personal link:\n{link}\n\n👥 Friends invited: {n}",
        "ref_reward": "🎉 Your friend joined! +{days} VIP days have been added to your account.",
        "like_msg": "💌 Like + message",
        "ask_like_msg": "💬 Write a short message (up to {max} characters). It will be sent with your like.",
        "btn_cancel": "❌ Cancel",
        "cancelled": "↩️ Cancelled.",
        "like_msg_in": "💌 Someone liked your profile and left you a message:\n\n«{text}»",
        "like_msg_sent": "✅ Your message and like have been sent!",
        "msg_limit": "⏳ You've reached today's message limit. VIP members get a higher limit.",
        "btn_search": "🔎 Who I'm looking for",
        "vip_only_search": "⭐ Choosing who to see is a VIP feature. Without VIP, you'll see everyone.",
        "search_saved": "✅ Your preferences have been saved!",
        "need_username": "💡 You don't have a Telegram @username. Add one in Settings → Username so your matches can contact you.",
        "btn_vip": "⭐ VIP",
        "btn_likes": "❤️ Who liked me",
        "vip_info": "⭐ VIP MEMBERSHIP\n\n✨ Your profile appears more often\n⭐ VIP badge on your profile\n❤️ See who liked you\n📸 Up to {photos} photos\n💞 Unlimited likes (free limit: {free} per day)\n🔎 Choose who you want to see\n💌 More messages with likes ({msgs_vip} per day instead of {msgs_free})",
        "vip_active": "⭐ Your VIP membership is active until {date}.",
        "invoice_title": "VIP",
        "invoice_desc": "⭐ VIP access for {days} days",
        "choose_plan": "👇 Choose the VIP plan that suits you:",
        "plan_label": "{days} d — {price} ⭐",
        "vip_thanks": "🎉 Thank you! Your VIP membership is active until {date}. ⭐",
        "likes_limit": "⏳ You've reached today's like limit. Get VIP for unlimited likes!",
        "likes_teaser": "❤️ {n} people liked you! Get VIP to see who they are.",
        "no_likes": "💌 No new likes yet. Check back later!",
        "paysupport": "💳 For payment questions or refund requests, contact {contact}.",
        "delete_confirm": "⚠️ Are you sure you want to delete your profile? This action cannot be undone.",
        "delete_yes": "🗑 Yes, delete",
        "delete_no": "↩️ Keep my profile",
        "delete_cancelled": "✅ Your profile is safe. Nothing was deleted.",
        "finish_form_first": "📝 You're currently creating your profile. Finish this step first.",
    },

    "ru": {
        "choose_lang": "🌐 Выбери язык, чтобы начать!",
        "menu": "✨ Добро пожаловать! Что будем делать?",
        "btn_create": "📝 Создать анкету",
        "btn_browse": "👀 Смотреть анкеты",
        "btn_my": "👤 Моя анкета",
        "btn_delete": "🗑 Удалить анкету",
        "btn_lang": "🌐 Язык",
        "ask_name": "👋 Для начала познакомимся! Как тебя зовут?",
        "ask_age": "🎂 Сколько тебе лет?",
        "age_bad": "⚠️ Напиши свой возраст числом.",
        "age_minor": "🔒 Извини, бот предназначен только для пользователей от 14 лет.",
        "ask_city": "📍 Из какого ты города?",
        "ask_gender": "🧑 Укажи свой пол:",
        "g_male": "👨 Мужчина",
        "g_female": "👩 Женщина",
        "ask_looking": "💞 С кем хочешь познакомиться?",
        "l_male": "👨 Мужчин",
        "l_female": "👩 Женщин",
        "l_any": "👥 Всех",
        "use_buttons": "👇 Выбери один из вариантов на кнопках ниже.",
        "ask_about": "💬 Расскажи немного о себе. Чем увлекаешься?",
        "ask_photo": "📸 Отправляй до {max} фотографий по одной. Когда закончишь, нажми «Готово».",
        "btn_done": "✅ Готово",
        "photo_added": "📸 Фото {n}/{max} добавлено!",
        "need_photo": "📷 Для продолжения отправь хотя бы одну фотографию.",
        "too_long": "✂️ Получилось слишком длинно! Максимум — {max} символов, у тебя — {n}.",
        "photo_bad": "📷 Пожалуйста, отправь именно фотографию.",
        "text_only": "✍️ Ответ нужно отправить текстом.",
        "saved": "🎉 Анкета готова! Желаю приятных знакомств.",
        "no_profile": "👤 У тебя пока нет анкеты.",
        "need_profile": "📝 Сначала создай анкету, чтобы воспользоваться этой функцией.",
        "no_more": "🔎 Пока больше нет новых анкет. Загляни чуть позже!",
        "like": "❤️ Нравится",
        "skip": "➡️ Дальше",
        "report": "🚩 Пожаловаться",
        "match": "💘 У вас взаимная симпатия! Можешь написать: ",
        "reported": "🚩 Спасибо! Жалоба получена.",
        "deleted": "🗑 Твоя анкета удалена.",
        "lang_set": "✅ Язык успешно изменён!",
        "btn_invite": "🎁 Пригласить друга",
        "invite_text": "🎁 Приглашай друзей и получай +{days} дн. VIP за каждого, кто создаст анкету!\n\n🔗 Твоя личная ссылка:\n{link}\n\n👥 Приглашено друзей: {n}",
        "ref_reward": "🎉 Твой друг присоединился! На аккаунт начислено +{days} дн. VIP.",
        "like_msg": "💌 Лайк с сообщением",
        "ask_like_msg": "💬 Напиши короткое сообщение (до {max} символов). Оно придёт вместе с твоим лайком.",
        "btn_cancel": "❌ Отмена",
        "cancelled": "↩️ Действие отменено.",
        "like_msg_in": "💌 Твоя анкета кому-то понравилась! Тебе оставили сообщение:\n\n«{text}»",
        "like_msg_sent": "✅ Лайк и сообщение отправлены!",
        "msg_limit": "⏳ На сегодня закончились сообщения. С VIP лимит выше.",
        "btn_search": "🔎 Кого ищу",
        "vip_only_search": "⭐ Выбор, кого искать, доступен с VIP. Без VIP ты видишь всех пользователей.",
        "search_saved": "✅ Настройки поиска сохранены!",
        "need_username": "💡 У тебя нет Telegram @username. Добавь его в Настройках → Имя пользователя, чтобы новые пары могли написать тебе.",
        "btn_vip": "⭐ VIP",
        "btn_likes": "❤️ Кто лайкнул",
        "vip_info": "⭐ VIP-ПОДПИСКА\n\n✨ Твою анкету показывают чаще\n⭐ Значок VIP в анкете\n❤️ Можно видеть, кто тебя лайкнул\n📸 До {photos} фотографий\n💞 Безлимитные лайки (бесплатно: {free} в день)\n🔎 Выбор, кого смотреть\n💌 Больше сообщений с лайками ({msgs_vip} в день вместо {msgs_free})",
        "vip_active": "⭐ Твой VIP активен до {date}.",
        "invoice_title": "VIP",
        "invoice_desc": "⭐ VIP-доступ на {days} дн.",
        "choose_plan": "👇 Выбери подходящий тариф VIP:",
        "plan_label": "{days} дн. — {price} ⭐",
        "vip_thanks": "🎉 Спасибо за покупку! VIP активен до {date}. ⭐",
        "likes_limit": "⏳ На сегодня закончились лайки. С VIP они безлимитные!",
        "likes_teaser": "❤️ Тебя лайкнули {n} человек! С VIP сможешь увидеть, кто именно.",
        "no_likes": "💌 Новых лайков пока нет. Загляни позже!",
        "paysupport": "💳 По вопросам оплаты и возврата напиши: {contact}.",
        "delete_confirm": "⚠️ Ты точно хочешь удалить свою анкету? Отменить это действие будет нельзя.",
        "delete_yes": "🗑 Да, удалить",
        "delete_no": "↩️ Оставить анкету",
        "delete_cancelled": "✅ Анкета остаётся с тобой. Ничего не удалено.",
        "finish_form_first": "📝 Ты сейчас заполняешь анкету. Сначала закончи текущий шаг.",
    },

    "hy": {
        "choose_lang": "🌐 Սկսելու համար ընտրեք լեզուն։",
        "menu": "✨ Բարի գալուստ։ Ի՞նչ եք ցանկանում անել։",
        "btn_create": "📝 Լրացնել հարցաթերթիկը",
        "btn_browse": "👀 Դիտել հարցաթերթիկները",
        "btn_my": "👤 Իմ հարցաթերթիկը",
        "btn_delete": "🗑 Ջնջել հարցաթերթիկը",
        "btn_lang": "🌐 Լեզու",
        "ask_name": "👋 Սկսենք ծանոթությունը։ Ի՞նչ է ձեր անունը։",
        "ask_age": "🎂 Քանի՞ տարեկան եք։",
        "age_bad": "⚠️ Խնդրում ենք տարիքը գրել թվով։",
        "age_minor": "🔒 Բոտը նախատեսված է միայն 14 և ավելի տարեկան օգտատերերի համար։",
        "ask_city": "📍 Ո՞ր քաղաքից եք։",
        "ask_gender": "🧑 Նշեք ձեր սեռը։",
        "g_male": "👨 Տղամարդ",
        "g_female": "👩 Կին",
        "ask_looking": "💞 Ո՞ւմ հետ կցանկանայիք ծանոթանալ։",
        "l_male": "👨 Տղամարդկանց",
        "l_female": "👩 Կանանց",
        "l_any": "👥 Բոլորին",
        "use_buttons": "👇 Խնդրում ենք ընտրել ստորև ներկայացված տարբերակներից մեկը։",
        "ask_about": "💬 Մի փոքր պատմեք ձեր մասին։ Ինչո՞վ եք սիրում զբաղվել։",
        "ask_photo": "📸 Ուղարկեք մինչև {max} լուսանկար՝ մեկ առ մեկ։ Ավարտելուց հետո սեղմեք «Պատրաստ է»։",
        "btn_done": "✅ Պատրաստ է",
        "photo_added": "📸 Ավելացվեց {n}/{max} լուսանկար։",
        "need_photo": "📷 Շարունակելու համար ուղարկեք առնվազն մեկ լուսանկար։",
        "too_long": "✂️ Տեքստը չափազանց երկար է։ Առավելագույնը՝ {max} նիշ, ձեր տեքստը՝ {n}։",
        "photo_bad": "📷 Խնդրում ենք ուղարկել լուսանկար։",
        "text_only": "✍️ Պատասխանը պետք է ուղարկել տեքստով։",
        "saved": "🎉 Ձեր հարցաթերթիկը պատրաստ է։ Հաջողություն նոր ծանոթություններում։",
        "no_profile": "👤 Դուք դեռ հարցաթերթիկ չունեք։",
        "need_profile": "📝 Այս հնարավորությունից օգտվելու համար նախ լրացրեք հարցաթերթիկը։",
        "no_more": "🔎 Այս պահին նոր հարցաթերթիկներ չկան։ Փորձեք ավելի ուշ։",
        "like": "❤️ Հավանել",
        "skip": "➡️ Հաջորդը",
        "report": "🚩 Բողոքել",
        "match": "💘 Ձեզ դուր եք եկել միմյանց։ Գրեք՝ ",
        "reported": "🚩 Շնորհակալություն։ Ձեր բողոքն ընդունվել է։",
        "deleted": "🗑 Ձեր հարցաթերթիկը ջնջվել է։",
        "lang_set": "✅ Լեզուն հաջողությամբ փոխվեց։",
        "btn_invite": "🎁 Հրավիրել ընկերոջը",
        "invite_text": "🎁 Հրավիրեք ընկերներին և ստացեք +{days} օր VIP յուրաքանչյուր ընկերոջ համար, ով կլրացնի հարցաթերթիկը։\n\n🔗 Ձեր անձնական հղումը՝\n{link}\n\n👥 Հրավիրված ընկերներ՝ {n}",
        "ref_reward": "🎉 Ձեր ընկերը միացավ։ Ձեր հաշվին ավելացվեց +{days} օր VIP։",
        "like_msg": "💌 Հավանել հաղորդագրությամբ",
        "ask_like_msg": "💬 Գրեք կարճ հաղորդագրություն (մինչև {max} նիշ)։ Այն կուղարկվի ձեր հավանման հետ։",
        "btn_cancel": "❌ Չեղարկել",
        "cancelled": "↩️ Գործողությունը չեղարկվեց։",
        "like_msg_in": "💌 Ինչ-որ մեկին դուր է եկել ձեր հարցաթերթիկը։ Ձեզ հաղորդագրություն են ուղարկել՝\n\n«{text}»",
        "like_msg_sent": "✅ Հավանումն ու հաղորդագրությունն ուղարկվել են։",
        "msg_limit": "⏳ Այսօրվա հաղորդագրությունների սահմանաչափը լրացել է։ VIP-ն ավելի բարձր սահմանաչափ ունի։",
        "btn_search": "🔎 Ում եմ փնտրում",
        "vip_only_search": "⭐ Որոնման նախընտրությունները փոխելը հասանելի է VIP օգտատերերին։ Առանց VIP-ի կտեսնեք բոլորին։",
        "search_saved": "✅ Որոնման կարգավորումները պահպանվել են։",
        "need_username": "💡 Դուք Telegram-ում @username չունեք։ Ավելացրեք այն Կարգավորումներ → Օգտանուն բաժնում, որպեսզի նոր ծանոթությունները կարողանան գրել ձեզ։",
        "btn_vip": "⭐ VIP",
        "btn_likes": "❤️ Ով է հավանել",
        "vip_info": "⭐ VIP ԲԱԺԱՆՈՐԴԱԳՐՈՒԹՅՈՒՆ\n\n✨ Ձեր հարցաթերթիկը ավելի հաճախ կցուցադրվի\n⭐ VIP նշան հարցաթերթիկի վրա\n❤️ Կտեսնեք, թե ով է ձեզ հավանել\n📸 Մինչև {photos} լուսանկար\n💞 Անսահմանափակ հավանումներ (անվճար՝ օրական {free})\n🔎 Կընտրեք՝ ում տեսնել\n💌 Ավելի շատ հաղորդագրություններ հավանումների հետ ({msgs_vip} օրական՝ {msgs_free}-ի փոխարեն)",
        "vip_active": "⭐ Ձեր VIP-ը ակտիվ է մինչև {date}։",
        "invoice_title": "VIP",
        "invoice_desc": "⭐ VIP հասանելիություն՝ {days} օրով",
        "choose_plan": "👇 Ընտրեք ձեզ հարմար VIP փաթեթը։",
        "plan_label": "{days} օր — {price} ⭐",
        "vip_thanks": "🎉 Շնորհակալություն։ Ձեր VIP-ը ակտիվ է մինչև {date}։ ⭐",
        "likes_limit": "⏳ Այսօրվա հավանումների սահմանաչափը լրացել է։ VIP-ով դրանք անսահմանափակ են։",
        "likes_teaser": "❤️ Ձեզ հավանել է {n} մարդ։ VIP-ով կտեսնեք՝ ովքեր են նրանք։",
        "no_likes": "💌 Նոր հավանումներ դեռ չկան։ Փորձեք ավելի ուշ։",
        "paysupport": "💳 Վճարման կամ գումարի վերադարձի հարցերով գրեք՝ {contact}։",
        "delete_confirm": "⚠️ Վստա՞հ եք, որ ցանկանում եք ջնջել ձեր հարցաթերթիկը։ Այս գործողությունը հնարավոր չի լինի հետարկել։",
        "delete_yes": "🗑 Այո, ջնջել",
        "delete_no": "↩️ Թողնել հարցաթերթիկը",
        "delete_cancelled": "✅ Ձեր հարցաթերթիկը պահպանված է։ Ոչինչ չի ջնջվել։",
        "finish_form_first": "📝 Դուք այժմ լրացնում եք հարցաթերթիկը։ Նախ ավարտեք ընթացիկ քայլը։",
    },
}

LANG_NAMES = {"en": "English", "ru": "Русский", "hy": "Հայերեն"}

# ---------------------------------------------------------------- storage


def load_db():
    try:
        with open(FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {"users": {}}


def save_db():
    tmp = FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False)
    os.replace(tmp, FILE)


db = load_db()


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
    return db["users"][uid]


def tr(uid, key):
    lang = get_user(uid)["lang"] or "en"
    return TEXTS[lang][key]


def btn(key):
    """Filter: message text equals this button in ANY language."""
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
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=name,
                    callback_data="lang:" + code,
                )
                for code, name in LANG_NAMES.items()
            ]
        ]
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


def delete_confirm_kb(uid):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=tr(uid, "delete_yes"),
                    callback_data="delete:confirm",
                ),
                InlineKeyboardButton(
                    text=tr(uid, "delete_no"),
                    callback_data="delete:cancel",
                ),
            ]
        ]
    )


def profile_kb(uid, target):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=tr(uid, "like"),
                    callback_data="like:" + target,
                ),
                InlineKeyboardButton(
                    text=tr(uid, "skip"),
                    callback_data="skip:" + target,
                ),
            ],
            [
                InlineKeyboardButton(
                    text=tr(uid, "like_msg"),
                    callback_data="msg:" + target,
                )
            ],
            [
                InlineKeyboardButton(
                    text=tr(uid, "report"),
                    callback_data="report:" + target,
                )
            ],
        ]
    )


# ---------------------------------------------------------------- states


class LikeMessage(StatesGroup):
    waiting = State()


class SetLooking(StatesGroup):
    choosing = State()


class Anketa(StatesGroup):
    name = State()
    age = State()
    gender = State()
    looking = State()
    city = State()
    about = State()
    photo = State()


# ---------------------------------------------------------------- helpers


def caption(p, vip=False):
    badge = "⭐ " if vip else ""
    return f"{badge}{p['name']}, {p['age']}\n📍 {p['city']}\n\n💬 {p['about']}"


def photos_of(p):
    return p.get("photos") or ([p["photo"]] if p.get("photo") else [])


async def send_profile(chat_id, p, markup=None, vip=False):
    photos = photos_of(p)
    cap = caption(p, vip)

    if not photos:
        await bot.send_message(chat_id, cap, reply_markup=markup)
    elif len(photos) == 1:
        await bot.send_photo(
            chat_id,
            photos[0],
            caption=cap,
            reply_markup=markup,
        )
    else:
        media = [
            InputMediaPhoto(
                media=fid,
                caption=cap if i == 0 else None,
            )
            for i, fid in enumerate(photos)
        ]
        await bot.send_media_group(chat_id, media)
        if markup:
            await bot.send_message(
                chat_id,
                "👇",
                reply_markup=markup,
            )


async def too_long(message, text, limit):
    if len(text) > limit:
        await message.answer(
            tr(message.from_user.id, "too_long").format(
                max=limit,
                n=len(text),
            )
        )
        return True
    return False


async def reward_referrer(user_id):
    user = get_user(user_id)
    ref_id = user.get("invited_by")

    if not ref_id or user.get("ref_rewarded"):
        return

    ref = db["users"].get(ref_id)
    if not ref or ref.get("ref_count", 0) >= REF_MAX:
        return

    user["ref_rewarded"] = True
    ref["ref_count"] = ref.get("ref_count", 0) + 1
    ref["vip_until"] = max(
        ref.get("vip_until", 0),
        time.time(),
    ) + REF_DAYS * 86400

    save_db()

    try:
        await bot.send_message(
            int(ref_id),
            tr(ref_id, "ref_reward").format(days=REF_DAYS),
        )
    except Exception:
        pass


def contact_html(uid, name):
    """@username if the person has one, plus a profile link as a fallback."""
    uname = get_user(uid).get("username")
    link = f'<a href="tg://user?id={uid}">{html.escape(name)}</a>'

    if uname:
        return f"@{html.escape(uname)} ({link})"

    return link


GENDER_KEYS = {
    "g_male": "m",
    "g_female": "f",
}

LOOKING_KEYS = {
    "l_male": "m",
    "l_female": "f",
    "l_any": "any",
}


def match_choice(text, options):
    """Turn a button text (in any language) into a code like 'm' / 'f' / 'any'."""
    for key, code in options.items():
        for lang in TEXTS:
            if text == TEXTS[lang][key]:
                return code
    return None


def default_looking(gender):
    """Free users see everyone (men and women). Only VIP can narrow it down."""
    return "any"


def with_looking(uid, profile):
    """Copy of the profile with the filter that really applies (VIP only can choose)."""
    if is_vip(uid):
        looking = profile.get("looking", "any")
    else:
        looking = default_looking(profile.get("gender"))

    return {
        **profile,
        "looking": looking,
    }


def compatible(a, b):
    """True only if a wants b's gender AND b wants a's gender."""
    if not b.get("gender"):
        return False

    a_ok = a.get("looking", "any") in ("any", b["gender"])
    b_ok = b.get("looking", "any") in ("any", a.get("gender"))

    return a_ok and b_ok


async def send_next(chat_id, uid):
    uid = str(uid)
    me = get_user(uid)

    if not me["profile"]:
        await bot.send_message(
            chat_id,
            tr(uid, "need_profile"),
        )
        return

    candidates = [
        other
        for other, u in db["users"].items()
        if other != uid
        and u["profile"]
        and u["reports"] < REPORTS_TO_HIDE
        and not u.get("banned")
        and other not in me["seen"]
        and compatible(
            with_looking(uid, me["profile"]),
            with_looking(other, u["profile"]),
        )
    ]

    if not candidates:
        await bot.send_message(
            chat_id,
            tr(uid, "no_more"),
        )
        return

    weights = [
        3 if is_vip(c) else 1
        for c in candidates
    ]

    target = random.choices(
        candidates,
        weights=weights,
    )[0]

    p = db["users"][target]["profile"]

    await send_profile(
        chat_id,
        p,
        profile_kb(uid, target),
        vip=is_vip(target),
    )


# ---------------------------------------------------------------- start & language


@dp.message(CommandStart())
async def start(
    message: Message,
    state: FSMContext,
    command: CommandObject,
):
    await state.clear()

    user = get_user(message.from_user.id)

    if not user.get("source"):
        raw = command.args or ""
        clean = "".join(
            ch for ch in raw
            if ch.isalnum() or ch in "_-"
        )[:30]

        if clean.startswith("ref_") and clean[4:].isdigit():
            referrer = clean[4:]

            if (
                referrer != str(message.from_user.id)
                and not user.get("profile")
                and db["users"].get(referrer, {}).get("profile")
            ):
                user["invited_by"] = referrer

            user["source"] = "referral"
        else:
            user["source"] = clean or "organic"

        save_db()

    if user["lang"] is None:
        await message.answer(
            "🌐 Choose your language / Выбери язык / Ընտրեք լեզուն",
            reply_markup=lang_kb(),
        )
    else:
        uid = message.from_user.id
        await message.answer(
            tr(uid, "menu"),
            reply_markup=menu_kb(uid),
        )


@dp.message(Command("menu"))
async def show_menu(message: Message, state: FSMContext):
    await state.clear()
    uid = message.from_user.id

    await message.answer(
        tr(uid, "menu"),
        reply_markup=menu_kb(uid),
    )


@dp.message(btn("btn_lang"), StateFilter(None))
async def change_lang(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "🌐 Choose your language / Выбери язык / Ընտրեք լեզուն",
        reply_markup=lang_kb(),
    )


@dp.callback_query(F.data.startswith("lang:"))
async def set_lang(callback: CallbackQuery):
    code = callback.data.split(":")[1]

    if code not in TEXTS:
        await callback.answer()
        return

    uid = callback.from_user.id
    get_user(uid)["lang"] = code
    save_db()

    await callback.message.edit_reply_markup(reply_markup=None)
    await callback.message.answer(tr(uid, "lang_set"))
    await callback.message.answer(
        tr(uid, "menu"),
        reply_markup=menu_kb(uid),
    )
    await callback.answer()

# ---------------------------------------------------------------- moderation


class BanMiddleware(BaseMiddleware):
    """Silently ignores everything from banned users."""

    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)

        if user:
            record = get_user(user.id)

            if record.get("username") != user.username:
                record["username"] = user.username
                save_db()

            if record.get("banned"):
                return None

        return await handler(event, data)


dp.message.outer_middleware(BanMiddleware())
dp.callback_query.outer_middleware(BanMiddleware())


def parse_id(message: Message):
    parts = message.text.split()

    if len(parts) < 2 or not parts[1].isdigit():
        return None

    return parts[1]


@dp.message(Command("myid"))
async def my_id(message: Message):
    await message.answer(f"🆔 Your ID: {message.from_user.id}")


@dp.message(Command("reports"), F.from_user.id == ADMIN_ID)
async def admin_reports(message: Message):
    rows = [
        (uid, u)
        for uid, u in db["users"].items()
        if u["reports"] > 0
    ]

    rows.sort(
        key=lambda r: r[1]["reports"],
        reverse=True,
    )

    if not rows:
        await message.answer("✅ Жалоб нет.")
        return

    lines = []

    for uid, u in rows[:30]:
        name = u["profile"]["name"] if u["profile"] else "-"
        mark = " [БАН]" if u.get("banned") else ""
        lines.append(
            f"{uid} | {name} | жалоб: {u['reports']}{mark}"
        )

    await message.answer(
        "🚩 Жалобы:\n\n"
        + "\n".join(lines)
        + "\n\n/view ID, /ban ID, /unban ID"
    )


@dp.message(Command("view"), F.from_user.id == ADMIN_ID)
async def admin_view(message: Message):
    uid = parse_id(message)

    if (
        uid is None
        or uid not in db["users"]
        or not db["users"][uid]["profile"]
    ):
        await message.answer(
            "⚠️ Использование: /view ID (анкета должна существовать)"
        )
        return

    await send_profile(
        message.chat.id,
        db["users"][uid]["profile"],
    )


@dp.message(Command("ban"), F.from_user.id == ADMIN_ID)
async def admin_ban(message: Message):
    uid = parse_id(message)

    if uid is None or uid not in db["users"]:
        await message.answer("⚠️ Использование: /ban ID")
        return

    db["users"][uid]["banned"] = True
    save_db()

    await message.answer(f"🚫 Пользователь забанен: {uid}")


@dp.message(Command("unban"), F.from_user.id == ADMIN_ID)
async def admin_unban(message: Message):
    uid = parse_id(message)

    if uid is None or uid not in db["users"]:
        await message.answer("⚠️ Использование: /unban ID")
        return

    db["users"][uid]["banned"] = False
    db["users"][uid]["reports"] = 0
    save_db()

    await message.answer(f"✅ Пользователь разбанен: {uid}")


# ---------------------------------------------------------------- backups & stats


def make_backup():
    if not os.path.exists(FILE):
        return None

    os.makedirs(BACKUP_DIR, exist_ok=True)

    name = time.strftime("dating_%Y-%m-%d_%H-%M-%S.json")

    shutil.copy2(
        FILE,
        os.path.join(BACKUP_DIR, name),
    )

    old_files = sorted(os.listdir(BACKUP_DIR))[:-BACKUPS_KEEP]

    for old in old_files:
        os.remove(os.path.join(BACKUP_DIR, old))

    return name


async def backup_loop():
    while True:
        try:
            make_backup()
        except Exception:
            logging.exception("backup failed")

        await asyncio.sleep(BACKUP_EVERY_HOURS * 3600)


@dp.message(Command("backup"), F.from_user.id == ADMIN_ID)
async def admin_backup(message: Message):
    name = make_backup()

    await message.answer(
        f"💾 Копия сохранена: {BACKUP_DIR}/{name}"
        if name
        else "⚠️ Нечего копировать."
    )


@dp.message(Command("stats"), F.from_user.id == ADMIN_ID)
async def admin_stats(message: Message):
    users = db["users"]
    now = time.time()

    midnight = time.mktime(
        time.strptime(
            time.strftime("%Y-%m-%d"),
            "%Y-%m-%d",
        )
    )

    with_profile = [
        u for u in users.values()
        if u["profile"]
    ]

    men = sum(
        1 for u in with_profile
        if u["profile"].get("gender") == "m"
    )

    women = sum(
        1 for u in with_profile
        if u["profile"].get("gender") == "f"
    )

    new_today = sum(
        1 for u in users.values()
        if u.get("joined", 0) >= midnight
    )

    vip = sum(
        1 for u in users.values()
        if u.get("vip_until", 0) > now
    )

    banned = sum(
        1 for u in users.values()
        if u.get("banned")
    )

    likes = sum(
        len(u["likes"])
        for u in users.values()
    )

    refs = sum(
        u.get("ref_count", 0)
        for u in users.values()
    )

    matches = 0

    for uid, u in users.items():
        for target in u["likes"]:
            if (
                target in users
                and uid in users[target]["likes"]
                and uid < target
            ):
                matches += 1

    payments = db.get("payments", [])

    refunded = sum(
        1 for x in payments
        if x.get("refunded")
    )

    stars = sum(
        x["amount"] for x in payments
        if not x.get("refunded")
    )

    sources = {}

    for u in users.values():
        entry = sources.setdefault(
            u.get("source") or "unknown",
            [0, 0],
        )

        entry[0] += 1

        if u["profile"]:
            entry[1] += 1

    source_lines = [
        f"{name}: {c[0]} (анкет: {c[1]})"
        for name, c in sorted(
            sources.items(),
            key=lambda kv: kv[1][0],
            reverse=True,
        )[:15]
    ]

    text = (
        f"👥 Пользователей: {len(users)} (сегодня новых: {new_today})\n"
        f"📝 С анкетами: {len(with_profile)} (М: {men}, Ж: {women})\n"
        f"⭐ VIP сейчас: {vip}\n"
        f"🚫 Забанено: {banned}\n"
        f"❤️ Лайков: {likes}\n"
        f"💘 Матчей: {matches}\n"
        f"💰 Оплат: {len(payments)}, звёзд: {stars}, возвратов: {refunded}\n"
        f"🎁 Приглашений засчитано: {refs}\n\n"
        f"🔗 Откуда пришли:\n"
        + ("\n".join(source_lines) or "-")
    )

    await message.answer(text)


@dp.message(Command("find"), F.from_user.id == ADMIN_ID)
async def admin_find(message: Message):
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        await message.answer(
            "🔎 Использование: /find @юзернейм или имя"
        )
        return

    query = parts[1].strip().lstrip("@").lower()
    rows = []

    for uid, u in db["users"].items():
        username = (u.get("username") or "").lower()
        name = u["profile"]["name"] if u["profile"] else ""

        if query and (
            query in username
            or query in name.lower()
        ):
            rows.append(
                f"{uid} | @{u.get('username') or '-'} | {name or '-'}"
            )

    await message.answer(
        "\n".join(rows[:10])
        if rows
        else "🔎 Никого не нашёл."
    )


@dp.message(Command("dbinfo"), F.from_user.id == ADMIN_ID)
async def admin_dbinfo(message: Message):
    exists = os.path.exists(FILE)
    size = os.path.getsize(FILE) if exists else 0
    users = len(db["users"])

    profiles = sum(
        1 for u in db["users"].values()
        if u["profile"]
    )

    await message.answer(
        f"📁 Папка данных: {DATA_DIR}\n"
        f"📄 Файл: {os.path.abspath(FILE)}\n"
        f"💾 Существует: {exists}, размер: {size} байт\n"
        f"👥 Пользователей: {users}, анкет: {profiles}\n"
        f"🕒 Бот запущен: {time.strftime('%d.%m %H:%M:%S', time.localtime(BOOT_TIME))}"
    )


# ---------------------------------------------------------------- menu buttons


@dp.message(btn("btn_create"), StateFilter(None))
async def create(message: Message, state: FSMContext):
    uid = message.from_user.id

    await state.clear()
    await state.set_state(Anketa.name)

    await message.answer(
        tr(uid, "ask_name"),
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(btn("btn_browse"), StateFilter(None))
async def browse(message: Message, state: FSMContext):
    await state.clear()

    await send_next(
        message.chat.id,
        message.from_user.id,
    )


@dp.message(btn("btn_my"), StateFilter(None))
async def my_profile(message: Message, state: FSMContext):
    await state.clear()

    uid = message.from_user.id
    p = get_user(uid)["profile"]

    if not p:
        await message.answer(tr(uid, "no_profile"))
        return

    await send_profile(
        message.chat.id,
        p,
        vip=is_vip(uid),
    )


@dp.message(btn("btn_delete"), StateFilter(None))
async def delete_profile(message: Message, state: FSMContext):
    uid = message.from_user.id
    user = get_user(uid)

    if not user["profile"]:
        await message.answer(
            tr(uid, "no_profile"),
            reply_markup=menu_kb(uid),
        )
        return

    await message.answer(
        "🗑",
        reply_markup=ReplyKeyboardRemove(),
    )

    await message.answer(
        tr(uid, "delete_confirm"),
        reply_markup=delete_confirm_kb(uid),
    )


@dp.callback_query(F.data.in_({"delete:confirm", "delete:cancel"}))
async def delete_profile_callback(callback: CallbackQuery):
    uid = callback.from_user.id
    user = get_user(uid)

    if callback.data == "delete:cancel":
        await callback.message.edit_text(
            tr(uid, "delete_cancelled"),
            reply_markup=None,
        )

        await callback.message.answer(
            tr(uid, "menu"),
            reply_markup=menu_kb(uid),
        )

        await callback.answer()
        return

    if not user["profile"]:
        await callback.message.edit_text(
            tr(uid, "no_profile"),
            reply_markup=None,
        )

        await callback.message.answer(
            tr(uid, "menu"),
            reply_markup=menu_kb(uid),
        )

        await callback.answer()
        return

    user["profile"] = None
    user["likes"] = []
    save_db()

    await callback.message.edit_text(
        tr(uid, "deleted"),
        reply_markup=None,
    )

    await callback.message.answer(
        tr(uid, "menu"),
        reply_markup=menu_kb(uid),
    )

    await callback.answer()


# ---------------------------------------------------------------- VIP (Telegram Stars)


def is_vip(uid):
    return get_user(uid).get("vip_until", 0) > time.time()


def fmt_date(ts):
    return time.strftime(
        "%d.%m.%Y",
        time.localtime(ts),
    )


def photo_limit(uid):
    return MAX_PHOTOS_VIP if is_vip(uid) else MAX_PHOTOS


def plan_label(uid, key):
    days, price = PLANS[key]
    day_days, day_price = PLANS["d1"]

    label = tr(uid, "plan_label").format(
        days=days,
        price=price,
    )

    save = round(
        (1 - (price / days) / (day_price / day_days)) * 100
    )

    if save > 0:
        label += f" (−{save}%)"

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
    """'vip:d7:123' -> ('d7', '123'). Old format 'vip:123' counts as the 30-day plan."""
    parts = payload.split(":")

    if len(parts) == 3 and parts[0] == "vip":
        return parts[1], parts[2]

    if len(parts) == 2 and parts[0] == "vip":
        return "d30", parts[1]

    return None, None


@dp.message(btn("btn_vip"), StateFilter(None))
async def vip_menu(message: Message, state: FSMContext):
    await state.clear()

    uid = message.from_user.id

    text = tr(uid, "vip_info").format(
        photos=MAX_PHOTOS_VIP,
        free=FREE_LIKES_PER_DAY,
        msgs_vip=VIP_LIKE_MSGS_PER_DAY,
        msgs_free=FREE_LIKE_MSGS_PER_DAY,
    )

    if is_vip(uid):
        text += "\n\n" + tr(uid, "vip_active").format(
            date=fmt_date(get_user(uid)["vip_until"])
        )

    text += "\n\n" + tr(uid, "choose_plan")

    await message.answer(
        text,
        reply_markup=plans_kb(uid),
    )


@dp.callback_query(F.data.startswith("buy:"))
async def buy_plan(callback: CallbackQuery):
    uid = callback.from_user.id
    key = callback.data.split(":")[1]

    if key not in PLANS:
        await callback.answer()
        return

    days, price = PLANS[key]

    await bot.send_invoice(
        chat_id=callback.message.chat.id,
        title=tr(uid, "invoice_title"),
        description=tr(uid, "invoice_desc").format(days=days),
        payload=f"vip:{key}:{uid}",
        currency="XTR",
        prices=[
            LabeledPrice(
                label="VIP",
                amount=price,
            )
        ],
    )

    await callback.answer()


@dp.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery):
    banned = db["users"].get(
        str(query.from_user.id),
        {},
    ).get("banned")

    key, uid = parse_payload(query.invoice_payload)

    ok = (
        key in PLANS
        and uid == str(query.from_user.id)
        and query.currency == "XTR"
        and query.total_amount == PLANS[key][1]
        and not banned
    )

    await query.answer(
        ok=ok,
        error_message=None if ok else "Payment unavailable",
    )


@dp.message(F.successful_payment)
async def paid(message: Message):
    uid = message.from_user.id
    sp = message.successful_payment
    user = get_user(uid)

    key, _ = parse_payload(sp.invoice_payload)
    days = PLANS[key][0] if key in PLANS else 30

    start_from = max(
        user.get("vip_until", 0),
        time.time(),
    )

    user["vip_until"] = start_from + days * 86400

    db.setdefault("payments", []).append(
        {
            "user": str(uid),
            "charge_id": sp.telegram_payment_charge_id,
            "amount": sp.total_amount,
            "plan": key,
            "days": days,
            "time": time.time(),
        }
    )

    save_db()

    await message.answer(
        tr(uid, "vip_thanks").format(
            date=fmt_date(user["vip_until"])
        ),
        reply_markup=menu_kb(uid),
    )

    if ADMIN_ID:
        try:
            await bot.send_message(
                ADMIN_ID,
                f"⭐ Оплата: {uid}, {sp.total_amount} звёзд ({days} дн.)",
            )
        except Exception:
            pass

# ---------------------------------------------------------------- payment support


@dp.message(Command("paysupport"))
async def pay_support(message: Message):
    await message.answer(
        tr(message.from_user.id, "paysupport").format(
            contact=PAY_CONTACT
        )
    )


@dp.message(Command("refund"), F.from_user.id == ADMIN_ID)
async def admin_refund(message: Message):
    uid = parse_id(message)

    if uid is None:
        await message.answer(
            "⚠️ Использование: /refund USER_ID"
        )
        return

    payments = [
        x for x in db.get("payments", [])
        if x["user"] == uid and not x.get("refunded")
    ]

    if not payments:
        await message.answer(
            "⚠️ Не найдена оплата без возврата."
        )
        return

    pay = payments[-1]

    try:
        await bot.refund_star_payment(
            user_id=int(uid),
            telegram_payment_charge_id=pay["charge_id"],
        )
    except Exception as e:
        await message.answer(f"❌ Ошибка возврата: {e}")
        return

    pay["refunded"] = True
    user = db["users"][uid]

    user["vip_until"] = max(
        0,
        user.get("vip_until", 0) - pay.get("days", 30) * 86400,
    )

    save_db()

    await message.answer(
        "✅ Возврат выполнен. Срок VIP уменьшен."
    )


# ---------------------------------------------------------------- invite / search / likes


@dp.message(btn("btn_invite"), StateFilter(None))
async def invite(message: Message, state: FSMContext):
    await state.clear()

    uid = message.from_user.id
    bot_info = await bot.get_me()

    link = (
        f"https://t.me/{bot_info.username}"
        f"?start=ref_{uid}"
    )

    n = get_user(uid).get("ref_count", 0)

    await message.answer(
        tr(uid, "invite_text").format(
            days=REF_DAYS,
            link=link,
            n=n,
        )
    )


@dp.message(btn("btn_search"), StateFilter(None))
async def search_menu(message: Message, state: FSMContext):
    await state.clear()

    uid = message.from_user.id

    if not get_user(uid)["profile"]:
        await message.answer(
            tr(uid, "need_profile"),
            reply_markup=menu_kb(uid),
        )
        return

    if not is_vip(uid):
        await message.answer(
            tr(uid, "vip_only_search"),
            reply_markup=menu_kb(uid),
        )
        return

    await state.set_state(SetLooking.choosing)

    await message.answer(
        tr(uid, "ask_looking"),
        reply_markup=looking_kb(uid),
    )


@dp.message(btn("btn_likes"), StateFilter(None))
async def who_liked(message: Message, state: FSMContext):
    await state.clear()

    uid = str(message.from_user.id)
    me = get_user(uid)

    likers = [
        other
        for other, user in db["users"].items()
        if uid in user["likes"]
        and user["profile"]
        and not user.get("banned")
        and other not in me["likes"]
    ]

    if not likers:
        await message.answer(
            tr(uid, "no_likes"),
            reply_markup=menu_kb(uid),
        )
        return

    if not is_vip(uid):
        await message.answer(
            tr(uid, "likes_teaser").format(n=len(likers)),
            reply_markup=menu_kb(uid),
        )
        return

    for other in likers[:10]:
        await send_profile(
            message.chat.id,
            db["users"][other]["profile"],
            profile_kb(uid, other),
            vip=is_vip(other),
        )


# ---------------------------------------------------------------- like with message


@dp.callback_query(F.data.regexp(r"^msg:\d+$"))
async def like_with_message(
    callback: CallbackQuery,
    state: FSMContext,
):
    uid = str(callback.from_user.id)
    target = callback.data.split(":")[1]

    me = get_user(uid)
    other = db["users"].get(target)

    if (
        not me["profile"]
        or not other
        or not other["profile"]
        or target == uid
    ):
        await callback.answer()
        return

    today = time.strftime("%Y-%m-%d")

    used = (
        me.get("msgs_today", 0)
        if me.get("msgs_day") == today
        else 0
    )

    limit = (
        VIP_LIKE_MSGS_PER_DAY
        if is_vip(uid)
        else FREE_LIKE_MSGS_PER_DAY
    )

    if used >= limit:
        await callback.answer(
            tr(uid, "msg_limit"),
            show_alert=True,
        )
        return

    await state.set_state(LikeMessage.waiting)

    await state.update_data(
        target=target,
        chat_id=callback.message.chat.id,
        msg_id=callback.message.message_id,
    )

    await callback.message.answer(
        tr(uid, "ask_like_msg").format(
            max=MAX_LIKE_MSG
        ),
        reply_markup=cancel_kb(uid),
    )

    await callback.answer()


@dp.message(LikeMessage.waiting)
async def like_message_text(
    message: Message,
    state: FSMContext,
):
    uid = str(message.from_user.id)

    if message.text is None:
        await message.answer(
            tr(uid, "text_only")
        )
        return

    if message.text in {
        TEXTS[lang]["btn_cancel"]
        for lang in TEXTS
    }:
        await state.clear()

        await message.answer(
            tr(uid, "cancelled"),
            reply_markup=menu_kb(uid),
        )
        return

    if await too_long(
        message,
        message.text,
        MAX_LIKE_MSG,
    ):
        return

    data = await state.get_data()

    await state.clear()

    target = data.get("target")
    me = get_user(uid)
    other = db["users"].get(target)

    if (
        not other
        or not other["profile"]
        or not me["profile"]
        or other.get("banned")
    ):
        await message.answer(
            tr(uid, "no_more"),
            reply_markup=menu_kb(uid),
        )
        return

    today = time.strftime("%Y-%m-%d")

    if me.get("msgs_day") != today:
        me["msgs_day"] = today
        me["msgs_today"] = 0

    limit = (
        VIP_LIKE_MSGS_PER_DAY
        if is_vip(uid)
        else FREE_LIKE_MSGS_PER_DAY
    )

    if me["msgs_today"] >= limit:
        await message.answer(
            tr(uid, "msg_limit"),
            reply_markup=menu_kb(uid),
        )
        return

    me["msgs_today"] += 1
    me["last_msg"] = message.text

    if target not in me["seen"]:
        me["seen"].append(target)

    if target not in me["likes"]:
        me["likes"].append(target)

    matched = uid in other["likes"]

    save_db()

    try:
        await bot.send_message(
            int(target),
            tr(target, "like_msg_in").format(
                text=message.text
            ),
        )

        if matched:
            await bot.send_message(
                uid,
                tr(uid, "match")
                + contact_html(
                    target,
                    other["profile"]["name"],
                ),
                parse_mode="HTML",
            )

            await bot.send_message(
                int(target),
                tr(target, "match")
                + contact_html(
                    uid,
                    me["profile"]["name"],
                ),
                parse_mode="HTML",
            )
        else:
            await send_profile(
                int(target),
                me["profile"],
                profile_kb(target, uid),
                vip=is_vip(uid),
            )

    except Exception:
        logging.exception(
            "could not deliver like with message"
        )

    try:
        await bot.edit_message_reply_markup(
            chat_id=data["chat_id"],
            message_id=data["msg_id"],
            reply_markup=None,
        )
    except Exception:
        pass

    await message.answer(
        tr(uid, "like_msg_sent"),
        reply_markup=menu_kb(uid),
    )

    await send_next(
        message.chat.id,
        uid,
    )


# ---------------------------------------------------------------- search preference


@dp.message(SetLooking.choosing)
async def set_looking(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    code = match_choice(
        message.text or "",
        LOOKING_KEYS,
    )

    if code is None:
        await message.answer(
            tr(uid, "use_buttons"),
            reply_markup=looking_kb(uid),
        )
        return

    get_user(uid)["profile"]["looking"] = code
    save_db()

    await state.clear()

    await message.answer(
        tr(uid, "search_saved"),
        reply_markup=menu_kb(uid),
    )


# ---------------------------------------------------------------- profile creation


@dp.message(Anketa.name)
async def get_name(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    if message.text is None:
        await message.answer(
            tr(uid, "text_only")
        )
        return

    if await too_long(
        message,
        message.text,
        MAX_NAME,
    ):
        return

    await state.update_data(
        name=message.text
    )

    await state.set_state(Anketa.age)

    await message.answer(
        tr(uid, "ask_age"),
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Anketa.age)
async def get_age(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    if (
        message.text is None
        or not message.text.isdigit()
        or int(message.text) > 99
    ):
        await message.answer(
            tr(uid, "age_bad")
        )
        return

    age = int(message.text)

    if age < MIN_AGE:
        await state.clear()

        await message.answer(
            tr(uid, "age_minor"),
            reply_markup=menu_kb(uid),
        )
        return

    await state.update_data(
        age=age
    )

    await state.set_state(Anketa.gender)

    await message.answer(
        tr(uid, "ask_gender"),
        reply_markup=gender_kb(uid),
    )


@dp.message(Anketa.gender)
async def get_gender(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    code = match_choice(
        message.text or "",
        GENDER_KEYS,
    )

    if code is None:
        await message.answer(
            tr(uid, "use_buttons"),
            reply_markup=gender_kb(uid),
        )
        return

    await state.update_data(
        gender=code
    )

    if is_vip(uid):
        await state.set_state(Anketa.looking)

        await message.answer(
            tr(uid, "ask_looking"),
            reply_markup=looking_kb(uid),
        )
    else:
        await state.update_data(
            looking=default_looking(code)
        )

        await state.set_state(Anketa.city)

        await message.answer(
            tr(uid, "ask_city"),
            reply_markup=ReplyKeyboardRemove(),
        )


@dp.message(Anketa.looking)
async def get_looking(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    code = match_choice(
        message.text or "",
        LOOKING_KEYS,
    )

    if code is None:
        await message.answer(
            tr(uid, "use_buttons"),
            reply_markup=looking_kb(uid),
        )
        return

    await state.update_data(
        looking=code
    )

    await state.set_state(Anketa.city)

    await message.answer(
        tr(uid, "ask_city"),
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Anketa.city)
async def get_city(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    if message.text is None:
        await message.answer(
            tr(uid, "text_only")
        )
        return

    if await too_long(
        message,
        message.text,
        MAX_CITY,
    ):
        return

    await state.update_data(
        city=message.text
    )

    await state.set_state(Anketa.about)

    await message.answer(
        tr(uid, "ask_about"),
        reply_markup=ReplyKeyboardRemove(),
    )


@dp.message(Anketa.about)
async def get_about(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    if message.text is None:
        await message.answer(
            tr(uid, "text_only")
        )
        return

    if await too_long(
        message,
        message.text,
        MAX_ABOUT,
    ):
        return

    await state.update_data(
        about=message.text
    )

    await state.set_state(Anketa.photo)

    await message.answer(
        tr(uid, "ask_photo").format(
            max=photo_limit(uid)
        ),
        reply_markup=ReplyKeyboardRemove(),
    )


async def finish_profile(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    data = await state.get_data()

    profile = {
        "name": data["name"],
        "age": data["age"],
        "gender": data["gender"],
        "looking": data["looking"],
        "city": data["city"],
        "about": data["about"],
        "photos": data["photos"],
    }

    get_user(uid)["profile"] = profile

    save_db()

    await reward_referrer(uid)

    await state.clear()

    await message.answer(
        tr(uid, "saved"),
        reply_markup=menu_kb(uid),
    )

    await send_profile(
        message.chat.id,
        profile,
        vip=is_vip(uid),
    )

    if not message.from_user.username:
        await message.answer(
            tr(uid, "need_username")
        )


@dp.message(Anketa.photo, F.photo)
async def get_photo(
    message: Message,
    state: FSMContext,
):
    uid = message.from_user.id

    data = await state.get_data()

    photos = data.get("photos", [])

    photos.append(
        message.photo[-1].file_id
    )

    await state.update_data(
        photos=photos
    )

    if len(photos) >= photo_limit(uid):
        await finish_profile(
            message,
            state,
        )
        return

    await message.answer(
        tr(uid, "photo_added").format(
            n=len(photos),
            max=photo_limit(uid),
        ),
        reply_markup=done_kb(uid),
    )


@dp.message(Anketa.photo, btn("btn_done"))
async def photos_done(
    message: Message,
    state: FSMContext,
):
    data = await state.get_data()

    if not data.get("photos"):
        await message.answer(
            tr(message.from_user.id, "need_photo")
        )
        return

    await finish_profile(
        message,
        state,
    )


@dp.message(Anketa.photo)
async def photo_bad(message: Message):
    await message.answer(
        tr(message.from_user.id, "photo_bad")
    )


# ---------------------------------------------------------------- like / skip / report


@dp.callback_query(
    F.data.regexp(r"^(like|skip|report):\d+$")
)
async def react(callback: CallbackQuery):
    action, target = callback.data.split(":")

    uid = str(callback.from_user.id)

    me = get_user(uid)

    if target not in db["users"] or target == uid:
        await callback.answer()
        return

    other = db["users"][target]

    if action == "like" and not is_vip(uid):
        today = time.strftime("%Y-%m-%d")

        if me.get("likes_day") != today:
            me["likes_day"] = today
            me["likes_today"] = 0

        if me["likes_today"] >= FREE_LIKES_PER_DAY:
            await callback.answer(
                tr(uid, "likes_limit"),
                show_alert=True,
            )
            return

        me["likes_today"] += 1

    if target not in me["seen"]:
        me["seen"].append(target)

    if action == "like":
        if target not in me["likes"]:
            me["likes"].append(target)

        if (
            uid in other["likes"]
            and other["profile"]
            and me["profile"]
        ):
            await bot.send_message(
                uid,
                tr(uid, "match")
                + contact_html(
                    target,
                    other["profile"]["name"],
                ),
                parse_mode="HTML",
            )

            await bot.send_message(
                target,
                tr(target, "match")
                + contact_html(
                    uid,
                    me["profile"]["name"],
                ),
                parse_mode="HTML",
            )

    elif action == "report":
        other["reports"] += 1

        await callback.message.answer(
            tr(uid, "reported")
        )

        if ADMIN_ID:
            try:
                await bot.send_message(
                    ADMIN_ID,
                    f"🚩 Жалоба на {target} "
                    f"(всего: {other['reports']})\n"
                    f"Последнее сообщение: "
                    f"{other.get('last_msg') or '-'}\n"
                    f"/view {target}\n"
                    f"/ban {target}",
                )
            except Exception:
                pass

    save_db()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.answer()

    await send_next(
        callback.message.chat.id,
        uid,
    )


# ---------------------------------------------------------------- run


async def main():
    await bot.delete_webhook()

    backup_task = asyncio.create_task(
        backup_loop()
    )  # noqa: F841 (keep a reference)

    await dp.start_polling(bot)


asyncio.run(main())
