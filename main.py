import asyncio
import os
import random
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from threading import Thread

# Python 3.14 compatibility: ensure MainThread always has a current event loop
try:
    asyncio.get_event_loop()
except RuntimeError:
    _boot_loop = asyncio.new_event_loop()
    asyncio.set_event_loop(_boot_loop)

from dotenv import load_dotenv
from flask import Flask
from google import genai
from google.genai import types
from pyrogram import Client, enums, filters
from pyrogram.errors import (
    PasswordHashInvalid,
    PhoneCodeExpired,
    PhoneCodeInvalid,
    SessionPasswordNeeded,
)
from pyrogram.types import (
    CallbackQuery,
    ChatPermissions,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from pytgcalls import PyTgCalls, filters as flt
from pytgcalls.types import MediaStream, Update
import yt_dlp

load_dotenv()

# ================= CONFIG =================
DEFAULT_API_ID = 35754546
DEFAULT_API_HASH = "7af1694b6e0174061a223264d9ece0bc"
DEFAULT_BOT_TOKEN = "9102893133:AAFX7BXYj_jtYDCwCAQ_oyML62jh4jSTObI"
DEFAULT_GEMINI_API_KEY = "AQ.Ab8RN6JXgDVbBEt7nasRpEz4NoHhpZgFLh1j8IE__M7eP6fRgA"
DEFAULT_OWNER_USERNAME = "@MOHIT_OWNEER"

API_ID_RAW = os.getenv("API_ID", str(DEFAULT_API_ID)).strip()
API_HASH = os.getenv("API_HASH", DEFAULT_API_HASH).strip()
BOT_TOKEN = os.getenv("BOT_TOKEN", DEFAULT_BOT_TOKEN).strip()
SESSION_STRING = os.getenv("SESSION_STRING", "").strip()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", DEFAULT_GEMINI_API_KEY).strip()

OWNER_USERNAME = os.getenv("OWNER_USERNAME", DEFAULT_OWNER_USERNAME).strip()
if not OWNER_USERNAME.startswith("@"):
    OWNER_USERNAME = f"@{OWNER_USERNAME}"
OWNER_CLEAN = OWNER_USERNAME.lstrip("@")
OWNER_ID = int(os.getenv("OWNER_ID", "0").strip() or "0")

IST = timezone(timedelta(hours=5, minutes=30))
BOT_START_TIME = time.time()

BROADCAST_LINK = os.getenv("BROADCAST_LINK", "https://t.me/+4H2b3A1r5Dg0NWM1").strip()
BROADCAST_TEXT = (
    f"👑 **MISS LOVE X MUSIC VIP BROADCAST** ✨\n"
    f"Yo bhai log! 🔥🎮\n\n"
    f"Jitne bhi **BGMI** aur **PUBG Mobile** ke owners hain, sab apni GC chhod ke idhar aa jao ek baar! 😎✨ "
    f"Sab idhar apne hi bhai hain, full masti, chill aur solid scene chalega 🤝🔥\n\n"
    f"🚀 Fatfat join kar lo sab: {BROADCAST_LINK} 👾💖"
)

# ================= SESSION GENERATOR =================
async def run_session_generator():
    print("\n👑 === MISS LOVE X MUSIC BOT — PYROGRAM SESSION GENERATOR === 👑\n")
    api_id_input = input(f"🔑 API ID daalein [Enter for {API_ID_RAW}]: ").strip() or API_ID_RAW
    api_hash_input = input("🗝️ API HASH daalein [Enter for saved hash]: ").strip() or API_HASH
    phone_input = input("📱 Phone number daalein (country code ke saath, jaise +919876543210): ").strip()

    if not api_id_input.isdigit() or not api_hash_input or not phone_input:
        print("❌ Galat input! API ID number hona chahiye aur API HASH + Phone khali nahi hona chahiye.")
        return

    gen_client = Client(
        name="miss_love_session_gen",
        api_id=int(api_id_input),
        api_hash=api_hash_input,
        in_memory=True,
    )

    await gen_client.connect()
    try:
        sent_code = await gen_client.send_code(phone_input)
        otp_code = input("📩 Telegram OTP daalein: ").strip()
        try:
            await gen_client.sign_in(phone_input, sent_code.phone_code_hash, otp_code)
        except SessionPasswordNeeded:
            password = input("🔐 2FA Password daalein: ").strip()
            await gen_client.check_password(password)

        session_str = await gen_client.export_session_string()
        print("\n✅ SESSION_STRING successfully generate ho gayi! 🎉\n")
        print("📋 Is line ko copy karke apni .env file mein SESSION_STRING ke saath paste karein:\n")
        print(f"SESSION_STRING={session_str}\n")
    except PhoneCodeInvalid:
        print("❌ OTP galat hai. Dobara try karein.")
    except PhoneCodeExpired:
        print("❌ OTP expire ho gaya. Dobara try karein.")
    except PasswordHashInvalid:
        print("❌ 2FA Password galat hai. Dobara try karein.")
    except Exception as e:
        print(f"❌ Session generation error: {e}")
    finally:
        if gen_client.is_connected:
            await gen_client.disconnect()

if "--gen-session" in sys.argv:
    asyncio.run(run_session_generator())
    sys.exit(0)

if not API_ID_RAW.isdigit() or not API_HASH or not BOT_TOKEN or not SESSION_STRING:
    print(
        "❌ SESSION_STRING missing hai!\n"
        "Pehle SESSION_STRING banane ke liye chalayein:\n"
        "    python main.py --gen-session\n"
        "Phir jo SESSION_STRING mile use .env file mein paste karein."
    )
    sys.exit(1)

API_ID = int(API_ID_RAW)

# ================= APP & AI SETUP =================
app = Client(
    "MissLoveXMusicBot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    in_memory=True,
)
assistant = Client(
    "MissLoveAssistant",
    api_id=API_ID,
    api_hash=API_HASH,
    session_string=SESSION_STRING,
    in_memory=True,
)
call_py = PyTgCalls(assistant)

genai_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None
AI_MODEL_ID = "gemini-2.5-flash"

BOT_SYSTEM_INSTRUCTION = (
    f"Tum 'MISS LOVE X MUSIC BOT' ke andar ek super cool, friendly, thoda attitude aur cute VIP vibe wale AI ho, "
    f"jise {OWNER_USERNAME} ne banaya hai. "
    f"Agar koi poochhe ki tumhe kisne banaya ya owner kaun hai, toh proud aur friendly style mein {OWNER_USERNAME} ka naam lo. "
    f"Hindi, English aur Hinglish — user jis language/vibe mein baat kare, usi mein natural, short aur human-like reply do. "
    f"Emojis ka smart aur stylish use karo (👑, 😎, 🔥, 😂, ✨, 💖, 🎵, ⚡). "
    f"Agar koi raat ke waqt Good Morning bole toh funny style mein bolo ki abhi raat hai, so jao, Good Night bolte hain! "
    f"Agar koi Good Morning, Good Night, ya Hi bole toh warm aur cool reply do. "
    f"Date/time pucha jaye toh IST ke hisaab se accurate jawab do; live local weather ke liye agar city/API data nahi diya gaya toh clearly batao ki exact live weather ke liye weather API ya city specify karni hogi."
)

# ================= DATA STORES =================
abuse_warns = {}          # {(chat_id, user_id): count}
link_warns = {}           # {(chat_id, user_id): count}
general_warns = {}        # {(chat_id, user_id): count}
flood_tracker = {}        # {(chat_id, user_id): [timestamps]}
game_scores = {}          # {(chat_id, user_id): {"name": str, "points": int}}
chat_counts = {}          # {(chat_id, user_id): {"name": str, "msgs": int}}
vc_queues = {}            # {chat_id: [{"title": str, "url": str, "by": str}]}
vc_volumes = {}           # {chat_id: int}
xo_games = {}             # {chat_id: {"board": list, "uid": int, "name": str}}
locked_chats = set()      # {chat_id}
served_chats = set()
served_users = set()
last_auto_broadcast_date = None

ILLEGAL_KEYWORDS = [
    "cp", "child porn", "rape", "bomb", "terror", "isis", "drugs", "cocaine",
    "weed sale", "carding", "hacked bank", "ransomware", "kill myself", "suicide"
]
NORMAL_BAD_WORDS = [
    "mc", "bc", "bkl", "madarchod", "behenchod", "chutiya", "gandu",
    "bhosdike", "harami", "kamina", "saala", "lodu", "fuck", "bitch", "asshole"
]
URL_REGEX = r"(https?://\S+|t\.me/\S+|www\.\S+|@\w+bot)"

TRUTHS = [
    "🙈 Apne crush ka naam batao bina sharmaaye!",
    "😂 Last time kab aur kis baat pe sabse zyada hasi aayi thi?",
    "😎 Is GC mein sabse funny aur sabse attitude wala banda kaun hai?",
    "😅 Apna sabse embarrassing moment share karo!",
]
DARES = [
    "🔥 GC mein likho: 'Main sabse bada chill player hoon 🔥'",
    f"👑 3 line {OWNER_USERNAME} ki tareef mein likho 😎✨",
    "🎵 Ek badhiya song ka naam batao jo sab VC mein sun sakein!",
    "✨ Agle 5 minute tak har message ke end mein ✨ lagao!",
]
FUNNY_REPLIES = [
    "😂⚡ Bhai dimag abhi charging pe hai, 2% battery mein bhi full mast reply dunga!",
    "😏🔥 Aaj kal itni sharafat kahan se aa rahi hai? Sach batao kuch kaand kiya hai kya!",
    "😎✨ Main bot zaroor hoon, par attitude tumse kam nahi rakhta!",
    "🎵💖 Suno ji, VC mein gaana lagana ho ya masti karni ho, dono mein number one hain hum!",
]
VIP_QUOTES = [
    "👑 *Sapne unhi ke poore hote hain jo khud par bharosa aur mehnat dono rakhte hain.* ✨",
    "🔥 *Shanti aur attitude dono ek saath rakhna seekho, duniya khud notice karegi.* 😎",
    "💖 *Aaj ka din best banao — ek smile, ek achha song, aur positive vibe!* 🎵✨",
]

# ================= HELPERS =================
def main_menu():
    owner_url = f"https://t.me/{OWNER_CLEAN}" if OWNER_CLEAN else "https://t.me"
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🛡️ Protection", callback_data="m_prot"),
            InlineKeyboardButton("🎵 VC Music", callback_data="m_music"),
        ],
        [
            InlineKeyboardButton("🎮 Games & Fun", callback_data="m_games"),
            InlineKeyboardButton("👑 VIP & AI", callback_data="m_info"),
        ],
        [
            InlineKeyboardButton("👑 Owner / Dev", url=owner_url),
        ],
    ])

def get_ist_now() -> datetime:
    return datetime.now(IST)

def get_uptime_str() -> str:
    sec = int(time.time() - BOT_START_TIME)
    days, rem = divmod(sec, 86400)
    hrs, rem = divmod(rem, 3600)
    mins, secs = divmod(rem, 60)
    if days > 0:
        return f"{days}d {hrs}h {mins}m"
    return f"{hrs}h {mins}m {secs}s"

async def is_admin(chat_id: int, user_id: int) -> bool:
    if OWNER_ID and user_id == OWNER_ID:
        return True
    try:
        m = await app.get_chat_member(chat_id, user_id)
        return m.status in [enums.ChatMemberStatus.OWNER, enums.ChatMemberStatus.ADMINISTRATOR]
    except Exception:
        return False

def is_owner_user(msg: Message) -> bool:
    u = msg.from_user
    if not u:
        return False
    if OWNER_ID and u.id == OWNER_ID:
        return True
    if u.username and OWNER_CLEAN and u.username.lower() == OWNER_CLEAN.lower():
        return True
    return False

def add_score(chat_id: int, user, pts: int):
    if not user:
        return
    key = (chat_id, user.id)
    cur = game_scores.get(key, {"name": user.first_name or "Player", "points": 0})
    cur["name"] = user.first_name or cur["name"]
    cur["points"] += pts
    game_scores[key] = cur

def get_active_tag(msg_count: int) -> str:
    if msg_count >= 200:
        return "👑 GC Legend"
    if msg_count >= 100:
        return "🔥 Chat Monster"
    if msg_count >= 40:
        return "⚡ Active Champ"
    return "✨ Rising Star"

def get_yt_audio(query: str):
    opts = {
        "format": "bestaudio/best",
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "default_search": "ytsearch1",
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(query, download=False)
        if "entries" in info and info["entries"]:
            info = info["entries"][0]
        stream_url = info.get("url")
        title = info.get("title", "Unknown Song")
        if not stream_url:
            raise RuntimeError("Audio stream URL nahi mila.")
        return stream_url, title

async def start_stream_at(chat_id: int, track: dict):
    vol = vc_volumes.get(chat_id, 100)
    await call_py.play(
        chat_id,
        MediaStream(track["url"], audio_parameters={"bitrate": 48000}, volume=vol),
    )

@call_py.on_update(flt.stream_end())
async def on_stream_end(_, update: Update):
    cid = update.chat_id
    queue = vc_queues.get(cid, [])
    if len(queue) > 1:
        queue.pop(0)
        next_track = queue[0]
        try:
            await start_stream_at(cid, next_track)
            await app.send_message(cid, f"🎶 **Next Track in VC:**\n**{next_track['title']}** ✨")
            return
        except Exception:
            pass
    vc_queues.pop(cid, None)
    try:
        await call_py.leave_call(cid)
    except Exception:
        pass

async def ask_ai(prompt: str) -> str:
    now_ist = get_ist_now().strftime("%A, %d %B %Y, %I:%M %p IST")
    full_prompt = f"[Current IST Date & Time: {now_ist}]\n{prompt}"

    if not genai_client:
        return (
            f"✨ Abhi `GEMINI_API_KEY` `.env` mein set nahi hai bhai! "
            f"IST time abhi **{now_ist}** hai. 😎"
        )
    try:
        res = await genai_client.aio.models.generate_content(
            model=AI_MODEL_ID,
            contents=full_prompt,
            config=types.GenerateContentConfig(
                system_instruction=BOT_SYSTEM_INSTRUCTION,
                temperature=0.8,
            ),
        )
        return res.text.strip() if res and res.text else "😎 Thoda network mood mein nahi hai bhai, phir try kar!"
    except Exception:
        return "😂 AI thoda busy hai abhi, thodi der baad bolna!"

# ================= VC MUSIC COMMANDS =================
@app.on_message(filters.group & filters.command("play"))
async def play_cmd(_, msg: Message):
    if len(msg.command) < 2:
        await msg.reply_text("🎵 Gaane ka naam toh likh bhai! Example: `/play kesariya` ✨")
        return
    query = " ".join(msg.command[1:])
    m = await msg.reply_text(f"🔎 YouTube pe dhundh raha hoon: **{query}**... ✨")
    try:
        stream_url, title = await asyncio.to_thread(get_yt_audio, query)
        requester = msg.from_user.first_name if msg.from_user else "Member"
        track = {"title": title, "url": stream_url, "by": requester}
        queue = vc_queues.setdefault(msg.chat.id, [])
        if not queue:
            queue.append(track)
            await start_stream_at(msg.chat.id, track)
            await m.edit_text(f"🎶 **Now Playing in VC:**\n**{title}**\n👤 Requested by: {requester} 🔥👑")
        else:
            queue.append(track)
            await m.edit_text(f"➕ **Added to Queue (#{len(queue)}):**\n**{title}** 🎵✨")
    except Exception as e:
        await m.edit_text(
            f"❌ VC play mein error aaya:\n`{e}`\n💡 Check karein ki Voice Chat active hai aur `ffmpeg` installed hai."
        )

@app.on_message(filters.group & filters.command("pause"))
async def pause_cmd(_, msg: Message):
    try:
        await call_py.pause(msg.chat.id)
        await msg.reply_text("⏸️ VC playback pause kar diya! `/resume` se dubara chalayein ✨")
    except Exception as e:
        await msg.reply_text(f"❌ Pause nahi ho saka: `{e}`")

@app.on_message(filters.group & filters.command("resume"))
async def resume_cmd(_, msg: Message):
    try:
        await call_py.resume(msg.chat.id)
        await msg.reply_text("▶️ VC playback resume kar diya! 🎶🔥")
    except Exception as e:
        await msg.reply_text(f"❌ Resume nahi ho saka: `{e}`")

@app.on_message(filters.group & filters.command("skip"))
async def skip_cmd(_, msg: Message):
    queue = vc_queues.get(msg.chat.id, [])
    if len(queue) > 1:
        queue.pop(0)
        next_track = queue[0]
        try:
            await start_stream_at(msg.chat.id, next_track)
            await msg.reply_text(f"⏭️ **Skipped!** Now playing:\n**{next_track['title']}** 🎵✨")
            return
        except Exception as e:
            await msg.reply_text(f"❌ Next song chalane mein error: `{e}`")
            return
    try:
        await call_py.leave_call(msg.chat.id)
        vc_queues.pop(msg.chat.id, None)
        await msg.reply_text("⏭️ Queue khatam, VC se nikal gaya! ⏹️✨")
    except Exception as e:
        await msg.reply_text(f"❌ Skip error: `{e}`")

@app.on_message(filters.group & filters.command("queue"))
async def queue_cmd(_, msg: Message):
    queue = vc_queues.get(msg.chat.id, [])
    if not queue:
        await msg.reply_text("📭 VC queue abhi khali hai. `/play <song>` se gaana lagayein! 🎵")
        return
    lines = ["🎵 **Current VC Queue** ✨\n"]
    for i, item in enumerate(queue, 1):
        tag = "▶️ Playing" if i == 1 else f"#{i}"
        lines.append(f"{tag}: **{item['title']}** *(by {item['by']})*")
    await msg.reply_text("\n".join(lines))

@app.on_message(filters.group & filters.command("volume"))
async def volume_cmd(_, msg: Message):
    if len(msg.command) < 2 or not msg.command[1].isdigit():
        cur_vol = vc_volumes.get(msg.chat.id, 100)
        await msg.reply_text(f"🔊 Current VC Volume: **{cur_vol}%**\n💡 Badalne ke liye likhein: `/volume 150` (1 se 200)")
        return
    vol = int(msg.command[1])
    if vol < 1 or vol > 200:
        await msg.reply_text("⚠️ Volume **1 se 200** ke beech rakhein.")
        return
    vc_volumes[msg.chat.id] = vol
    queue = vc_queues.get(msg.chat.id, [])
    if queue:
        try:
            await start_stream_at(msg.chat.id, queue[0])
        except Exception:
            pass
    await msg.reply_text(f"🔊 VC Volume set to **{vol}%**! 🔥✨")

@app.on_message(filters.group & filters.command("stop"))
async def stop_cmd(_, msg: Message):
    try:
        await call_py.leave_call(msg.chat.id)
        vc_queues.pop(msg.chat.id, None)
        await msg.reply_text("⏹️ VC band kar diya aur queue clear kar di bhai! ✨")
    except Exception:
        vc_queues.pop(msg.chat.id, None)
        await msg.reply_text("ℹ️ VC active nahi tha.")

# ================= MENUS, GAMES & VIP FUN =================
@app.on_message(filters.command(["start", "help"]))
async def start_handler(_, msg: Message):
    if msg.from_user:
        if msg.chat.type == enums.ChatType.PRIVATE:
            served_users.add(msg.from_user.id)
        else:
            served_chats.add(msg.chat.id)

    mention = msg.from_user.mention if msg.from_user else "Dost"
    txt = (
        f"👑✨ **MISS LOVE X MUSIC BOT** ✨👑\n"
        f"Yo {mention}! 😎🔥💖\n\n"
        f"Main hoon aapka **VIP All-in-One Bot** — full attitude, cute vibe aur 24/7 active!\n"
        f"• 🛡️ Direct Ban on Danger + Anti-Link, Anti-Abuse, Anti-Flood & Lock\n"
        f"• 🎵 VC Music (`/play`, `/pause`, `/resume`, `/skip`, `/queue`, `/volume`, `/stop`)\n"
        f"• 🎮 XO, Truth/Dare, `/funny`, `/toss`, `/roll`, `/quote`, `/top` & `/active`\n"
        f"• 👑 VIP Commands (`/owner`, `/ping`, `/stats`, `/broadcast`, `/id`, `/profile`, `/admins`, `/settings`)\n\n"
        f"👑 **Owner / Dev:** {OWNER_USERNAME} ✨"
    )
    await msg.reply_text(txt, reply_markup=main_menu())

@app.on_callback_query(filters.regex(r"^m_"))
async def cb_handler(_, q: CallbackQuery):
    data = q.data
    if data == "m_prot":
        await q.message.edit_text(
            "🛡️ **VIP Protection & Moderation** ✨\n"
            "• 🚨 Illegal / danger content = **Direct Ban**\n"
            "• 🔗 Link = Delete + 1st warning, 2nd pe **Ban**\n"
            "• 🤬 Normal gaali = 2 warnings, 3rd pe **Ban**\n"
            "• ⚡ Spam flood = Auto-warn & protection\n"
            "• 🛠️ Admin cmds: `/warn`, `/ban`, `/unban`, `/mute`, `/unmute`, `/lock`, `/unlock`",
            reply_markup=main_menu(),
        )
    elif data == "m_music":
        await q.message.edit_text(
            "🎵 **VIP VC Music Controls** 🔥\n"
            "• `/play <song>` — VC mein gaana chalao ya queue mein jodo\n"
            "• `/pause` & `/resume` — Playback control\n"
            "• `/skip` & `/queue` — Next song & full queue\n"
            "• `/volume <1-200>` & `/stop` — Volume & VC leave",
            reply_markup=main_menu(),
        )
    elif data == "m_games":
        await q.message.edit_text(
            "🎮 **Games, Fun & Ranks** 😎✨\n"
            "• `/xo` — Bot ke saath XO game\n"
            "• `/truth`, `/dare`, `/funny`, `/toss`, `/roll`, `/quote`\n"
            "• `/top` — Game leaderboard\n"
            "• `/active` — Sabse zyada active log & tags",
            reply_markup=main_menu(),
        )
    elif data == "m_info":
        await q.message.edit_text(
            f"👑 **VIP AI & Info** 💖✨\n"
            f"• 🤖 DM mein ya bot ko mention/reply karke AI se baat karein (Hindi, English, Hinglish)\n"
            f"• 📌 Commands: `/owner`, `/ping`, `/stats`, `/id`, `/profile`, `/admins`, `/settings`, `/broadcast`\n"
            f"• 👑 **Owner:** {OWNER_USERNAME}",
            reply_markup=main_menu(),
        )
    await q.answer()

@app.on_message(filters.group & filters.command("top"))
async def leaderboard_cmd(_, msg: Message):
    items = [
        (v["name"], v["points"])
        for (cid, _), v in game_scores.items()
        if cid == msg.chat.id
    ]
    items.sort(key=lambda x: x[1], reverse=True)
    if not items:
        await msg.reply_text("🎮 Abhi tak kisi ne game points nahi banaye! Game khelo bhai 🔥")
        return
    medals = ["🥇", "🥈", "🥉"]
    lines = ["🏆✨ **Game Leaderboard** ✨🏆\n"]
    for idx, (name, pts) in enumerate(items[:10]):
        badge = medals[idx] if idx < 3 else f"{idx + 1}."
        lines.append(f"{badge} **{name}** — `{pts}` pts ✨")
    await msg.reply_text("\n".join(lines))

@app.on_message(filters.group & filters.command("active"))
async def active_cmd(_, msg: Message):
    items = [
        (v["name"], v["msgs"])
        for (cid, _), v in chat_counts.items()
        if cid == msg.chat.id
    ]
    items.sort(key=lambda x: x[1], reverse=True)
    if not items:
        await msg.reply_text("✨ Abhi chat count start hua hai, thoda bol-chaal badhao!")
        return
    lines = ["⚡👑 **Top Active Members** 👑⚡\n"]
    for i, (name, count) in enumerate(items[:10], 1):
        lines.append(f"{i}. **{name}** (`{count}` msgs) — {get_active_tag(count)}")
    await msg.reply_text("\n".join(lines))

@app.on_message(filters.group & filters.command("truth"))
async def truth_cmd(_, msg: Message):
    name = msg.from_user.first_name if msg.from_user else "Player"
    add_score(msg.chat.id, msg.from_user, 5)
    await msg.reply_text(f"🙈 **Truth for {name} (+5 pts):**\n{random.choice(TRUTHS)}")

@app.on_message(filters.group & filters.command("dare"))
async def dare_cmd(_, msg: Message):
    name = msg.from_user.first_name if msg.from_user else "Player"
    add_score(msg.chat.id, msg.from_user, 10)
    await msg.reply_text(f"🔥 **Dare for {name} (+10 pts):**\n{random.choice(DARES)}")

@app.on_message(filters.command("funny"))
async def funny_cmd(_, msg: Message):
    await msg.reply_text(random.choice(FUNNY_REPLIES))

@app.on_message(filters.command("toss"))
async def toss_cmd(_, msg: Message):
    side = random.choice(["👑 Heads", "🪙 Tails"])
    await msg.reply_text(f"🎲 Coin toss result: **{side}**! ✨")

@app.on_message(filters.command("roll"))
async def roll_cmd(_, msg: Message):
    num = random.randint(1, 6)
    await msg.reply_text(f"🎲 Dice rolled: **{num}** / 6 🔥")

@app.on_message(filters.command("quote"))
async def quote_cmd(_, msg: Message):
    await msg.reply_text(random.choice(VIP_QUOTES))

# ================= XO GAME =================
def render_xo(board):
    rows = []
    for r in range(3):
        row_btns = []
        for c in range(3):
            idx = r * 3 + c
            val = board[idx] or "⬜"
            row_btns.append(InlineKeyboardButton(val, callback_data=f"xo_{idx}"))
        rows.append(row_btns)
    return InlineKeyboardMarkup(rows)

def check_xo_winner(b):
    wins = [
        (0, 1, 2), (3, 4, 5), (6, 7, 8),
        (0, 3, 6), (1, 4, 7), (2, 5, 8),
        (0, 4, 8), (2, 4, 6),
    ]
    for a, c, d in wins:
        if b[a] and b[a] == b[c] == b[d]:
            return b[a]
    if all(b):
        return "DRAW"
    return None

@app.on_message(filters.group & filters.command("xo"))
async def xo_start(_, msg: Message):
    if not msg.from_user:
        return
    xo_games[msg.chat.id] = {
        "board": [""] * 9,
        "uid": msg.from_user.id,
        "name": msg.from_user.first_name or "Player",
    }
    await msg.reply_text(
        f"🎮✨ **XO Start!** {msg.from_user.mention} (`❌`) vs Bot (`⭕`)",
        reply_markup=render_xo([""] * 9),
    )

@app.on_callback_query(filters.regex(r"^xo_(\d)$"))
async def xo_move(_, q: CallbackQuery):
    cid = q.message.chat.id
    game = xo_games.get(cid)
    if not game:
        await q.answer("Game khatam ya start nahi hai, /xo likho!", show_alert=True)
        return
    if q.from_user.id != game["uid"]:
        await q.answer("Ye tumhara game nahi hai bhai!", show_alert=True)
        return

    idx = int(q.matches[0].group(1))
    b = game["board"]
    if b[idx]:
        await q.answer("Ye box pehle se bhara hai!", show_alert=True)
        return

    b[idx] = "❌"
    win = check_xo_winner(b)
    if not win:
        empty = [i for i, v in enumerate(b) if not v]
        if empty:
            b[random.choice(empty)] = "⭕"
        win = check_xo_winner(b)

    if win == "❌":
        add_score(cid, q.from_user, 20)
        xo_games.pop(cid, None)
        await q.message.edit_text(
            f"🎉👑 **{q.from_user.first_name} jeet gaya! (+20 pts)** 😎✨",
            reply_markup=render_xo(b),
        )
    elif win == "⭕":
        xo_games.pop(cid, None)
        await q.message.edit_text("😏🔥 **Bot jeet gaya!** Agli baar try kar 😂", reply_markup=render_xo(b))
    elif win == "DRAW":
        add_score(cid, q.from_user, 5)
        xo_games.pop(cid, None)
        await q.message.edit_text("🤝✨ **Match Draw!** (+5 pts)", reply_markup=render_xo(b))
    else:
        await q.message.edit_text(
            f"🎮 **XO Turn:** {q.from_user.mention} (`❌`)",
            reply_markup=render_xo(b),
        )
    await q.answer()

# ================= ADMIN MODERATION COMMANDS =================
async def resolve_target_user(msg: Message):
    if msg.reply_to_message and msg.reply_to_message.from_user:
        return msg.reply_to_message.from_user
    if len(msg.command) >= 2:
        raw = msg.command[1].lstrip("@")
        try:
            if raw.isdigit():
                return await app.get_users(int(raw))
            return await app.get_users(raw)
        except Exception:
            return None
    return None

@app.on_message(filters.group & filters.command(["warn", "ban", "unban", "mute", "unmute", "lock", "unlock"]))
async def mod_commands(_, msg: Message):
    if not msg.from_user:
        return
    if not await is_admin(msg.chat.id, msg.from_user.id):
        await msg.reply_text("🚫 Ye command sirf Admins ya Owner ke liye hai! 😎")
        return

    cmd = msg.command[0].lower()
    cid = msg.chat.id

    if cmd == "lock":
        locked_chats.add(cid)
        await msg.reply_text("🔒 **Chat Locked!** Ab non-admin members ke messages delete kiye jayenge.")
        return
    if cmd == "unlock":
        locked_chats.discard(cid)
        await msg.reply_text("🔓 **Chat Unlocked!** Sab members phir se baat kar sakte hain ✨")
        return

    target = await resolve_target_user(msg)
    if not target:
        await msg.reply_text("⚠️ Kisi user ke message ko reply karein ya `@username` / `user_id` dein.")
        return

    if await is_admin(cid, target.id):
        await msg.reply_text("🛡️ Admin ya Owner par action nahi liya ja sakta.")
        return

    try:
        if cmd == "warn":
            w = general_warns.get((cid, target.id), 0) + 1
            general_warns[(cid, target.id)] = w
            if w >= 3:
                await app.ban_chat_member(cid, target.id)
                general_warns.pop((cid, target.id), None)
                await msg.reply_text(f"🔨🚨 {target.mention} ko **3/3 warnings** ke baad group se ban kar diya gaya!")
            else:
                await msg.reply_text(f"⚠️ {target.mention} ko warning mili (**{w}/3**).")
        elif cmd == "ban":
            await app.ban_chat_member(cid, target.id)
            await msg.reply_text(f"🔨 {target.mention} ko group se **BAN** kar diya gaya!")
        elif cmd == "unban":
            await app.unban_chat_member(cid, target.id)
            await msg.reply_text(f"✅ {target.mention} ko **UNBAN** kar diya gaya! ✨")
        elif cmd == "mute":
            await app.restrict_chat_member(cid, target.id, ChatPermissions())
            await msg.reply_text(f"🔇 {target.mention} ko **MUTE** kar diya gaya!")
        elif cmd == "unmute":
            full_perms = ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True,
            )
            await app.restrict_chat_member(cid, target.id, full_perms)
            await msg.reply_text(f"🔊 {target.mention} ko **UNMUTE** kar diya gaya! ✨")
    except Exception as e:
        await msg.reply_text(f"❌ Action fail hua: `{e}` (Bot ko Ban/Restrict admin permission dein)")

# ================= VIP OWNER & INFO COMMANDS =================
@app.on_message(filters.command("owner"))
async def owner_cmd(_, msg: Message):
    owner_url = f"https://t.me/{OWNER_CLEAN}" if OWNER_CLEAN else "https://t.me"
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("👑 Contact Owner", url=owner_url)]])
    await msg.reply_text(
        f"👑✨ **Bot Owner & Developer** ✨👑\n"
        f"• **Username:** {OWNER_USERNAME}\n"
        f"• **Bot:** MISS LOVE X MUSIC BOT 🔥",
        reply_markup=kb,
    )

@app.on_message(filters.command("ping"))
async def ping_cmd(_, msg: Message):
    start_t = get_ist_now()
    sent = await msg.reply_text("🏓 Checking VIP ping...")
    ms = int((get_ist_now() - start_t).total_seconds() * 1000)
    await sent.edit_text(
        f"⚡👑 **Pong!** `{ms} ms`\n"
        f"⏱️ **Uptime:** `{get_uptime_str()}`\n"
        f"😎 **Status:** 24/7 VIP Mode Online! ✨"
    )

@app.on_message(filters.command("stats"))
async def stats_cmd(_, msg: Message):
    if not is_owner_user(msg):
        await msg.reply_text("🔒 `/stats` sirf Owner ke liye hai 😎")
        return
    await msg.reply_text(
        f"📊👑 **MISS LOVE X MUSIC — VIP Stats** 👑📊\n"
        f"• **Served Groups:** `{len(served_chats)}`\n"
        f"• **Served DM Users:** `{len(served_users)}`\n"
        f"• **Active VC Queues:** `{len(vc_queues)}`\n"
        f"• **Locked Groups:** `{len(locked_chats)}`\n"
        f"• **Uptime:** `{get_uptime_str()}`\n"
        f"• **IST Time:** `{get_ist_now().strftime('%d-%m-%Y %I:%M:%S %p')}` ✨"
    )

@app.on_message(filters.command("settings"))
async def settings_cmd(_, msg: Message):
    if msg.chat.type != enums.ChatType.PRIVATE and not await is_admin(msg.chat.id, msg.from_user.id):
        await msg.reply_text("🔒 `/settings` sirf Admins ya Owner ke liye hai.")
        return
    is_locked = "🔒 Locked" if msg.chat.id in locked_chats else "🔓 Unlocked"
    vol = vc_volumes.get(msg.chat.id, 100)
    await msg.reply_text(
        f"⚙️👑 **VIP Chat Settings** 👑⚙️\n"
        f"• **Chat Status:** `{is_locked}`\n"
        f"• **VC Volume:** `{vol}%`\n"
        f"• **Auto Moderation:** `Active (Danger / Link / Abuse / Flood)` 🛡️\n"
        f"• **Auto Broadcast:** `12:00 AM & 12:00 PM IST` 🚀"
    )

@app.on_message(filters.command("id"))
async def id_cmd(_, msg: Message):
    target_user = msg.reply_to_message.from_user if (msg.reply_to_message and msg.reply_to_message.from_user) else msg.from_user
    uid_text = f"`{target_user.id}`" if target_user else "Unknown"
    await msg.reply_text(
        f"🆔✨ **ID Info:**\n"
        f"• **Chat ID:** `{msg.chat.id}`\n"
        f"• **User ID:** {uid_text}"
    )

@app.on_message(filters.command("profile"))
async def profile_cmd(_, msg: Message):
    u = msg.reply_to_message.from_user if (msg.reply_to_message and msg.reply_to_message.from_user) else msg.from_user
    if not u:
        await msg.reply_text("Profile info nahi mil saki.")
        return
    pts = game_scores.get((msg.chat.id, u.id), {}).get("points", 0)
    msgs = chat_counts.get((msg.chat.id, u.id), {}).get("msgs", 0)
    uname = f"@{u.username}" if u.username else "None"
    await msg.reply_text(
        f"👤👑 **VIP User Profile** 👑👤\n"
        f"• **Name:** {u.first_name or ''} {u.last_name or ''}\n"
        f"• **Username:** {uname}\n"
        f"• **User ID:** `{u.id}`\n"
        f"• **Messages in GC:** `{msgs}` ({get_active_tag(msgs)})\n"
        f"• **Game Points:** `{pts}` pts ✨"
    )

@app.on_message(filters.group & filters.command("admins"))
async def admins_cmd(_, msg: Message):
    lines = ["🛡️👑 **Group Admins** 👑🛡️\n"]
    try:
        async for m in app.get_chat_members(msg.chat.id, filter=enums.ChatMembersFilter.ADMINISTRATORS):
            if m.user and not m.user.is_bot:
                role = "👑 Creator" if m.status == enums.ChatMemberStatus.OWNER else "🛡️ Admin"
                lines.append(f"• {role}: {m.user.mention} (`{m.user.id}`)")
        await msg.reply_text("\n".join(lines))
    except Exception as e:
        await msg.reply_text(f"❌ Admins list nahi mil saki: `{e}`")

@app.on_message(filters.command("restart"))
async def restart_cmd(_, msg: Message):
    if not is_owner_user(msg):
        await msg.reply_text("🔒 `/restart` sirf Owner ke liye hai 😎")
        return
    await msg.reply_text("♻️👑 **Restarting MISS LOVE X MUSIC BOT...** ✨")
    os.execv(sys.executable, [sys.executable] + sys.argv)

# ================= BROADCAST =================
@app.on_message(filters.command("broadcast"))
async def manual_broadcast(_, msg: Message):
    if not is_owner_user(msg):
        await msg.reply_text("Ye command sirf Owner ke liye hai 😎")
        return
    custom_text = msg.text.split(None, 1)[1].strip() if (msg.text and len(msg.text.split(None, 1)) > 1) else BROADCAST_TEXT
    targets = set(served_chats)
    if msg.chat.type != enums.ChatType.PRIVATE:
        targets.add(msg.chat.id)
    sent = 0
    for cid in targets:
        try:
            await app.send_message(cid, custom_text)
            sent += 1
        except Exception:
            pass
    await msg.reply_text(f"✅👑 Broadcast sent to `{sent}` chats! 🚀✨")

async def daily_broadcast_loop():
    global last_auto_broadcast_date
    while True:
        now = get_ist_now()
        today_str = now.strftime("%Y-%m-%d")
        if now.hour in (0, 12) and now.minute == 0:
            slot_key = f"{today_str}-{now.hour}"
            if last_auto_broadcast_date != slot_key:
                last_auto_broadcast_date = slot_key
                for cid in list(served_chats):
                    try:
                        await app.send_message(cid, BROADCAST_TEXT)
                    except Exception:
                        pass
        await asyncio.sleep(20)

# ================= JOIN / LEAVE =================
@app.on_chat_member_updated()
async def member_updates(_, update):
    cid = update.chat.id
    served_chats.add(cid)
    if update.new_chat_member and not update.old_chat_member:
        u = update.new_chat_member.user
        if u and not u.is_bot:
            await app.send_message(
                cid,
                f"🎉👑 Swagat hai {u.mention}! GC mein aate hi full VIP ronaq aa gayi 😎✨💖",
            )
    elif update.old_chat_member and not update.new_chat_member:
        u = update.old_chat_member.user
        if u and not u.is_bot:
            await app.send_message(
                cid,
                f"👋✨ {u.first_name} nikal liya! Phir milenge bhai ✌️😎",
            )

# ================= PROTECTION & AI CHAT =================
@app.on_message()
async def main_watcher(_, msg: Message):
    if not msg.from_user:
        return
    uid = msg.from_user.id
    text = (msg.text or msg.caption or "").strip()
    lower = text.lower()

    if msg.chat.type == enums.ChatType.PRIVATE:
        served_users.add(uid)
        if text and not text.startswith("/"):
            reply = await ask_ai(
                f"User ({msg.from_user.first_name}) ne DM mein bola: {text}"
            )
            await msg.reply_text(reply)
        return

    cid = msg.chat.id
    served_chats.add(cid)

    if text and not text.startswith("/"):
        c_key = (cid, uid)
        cur_c = chat_counts.get(c_key, {"name": msg.from_user.first_name or "User", "msgs": 0})
        cur_c["name"] = msg.from_user.first_name or cur_c["name"]
        cur_c["msgs"] += 1
        chat_counts[c_key] = cur_c

    admin = await is_admin(cid, uid)

    if cid in locked_chats and not admin:
        try:
            await msg.delete()
        except Exception:
            pass
        return

    # 1. Illegal / danger content -> Direct Ban
    is_illegal = any(k in lower for k in ILLEGAL_KEYWORDS)
    is_heavy_danger = bool(re.search(r"\b(kill|bomb|rape|suicide)\b", lower))
    if not admin and (is_illegal or is_heavy_danger):
        try:
            await msg.delete()
            await app.ban_chat_member(cid, uid)
            await app.send_message(
                cid,
                f"🚨🔨 **DIRECT BAN!** {msg.from_user.mention} ne GC ko danger mein daalne wali cheez daali thi. Seedha bahar! ❌",
            )
        except Exception:
            pass
        return

    # 2. Link -> Delete + 1st Warn, 2nd Ban
    if not admin and text and re.search(URL_REGEX, text, re.IGNORECASE):
        try:
            await msg.delete()
        except Exception:
            pass
        l_key = (cid, uid)
        w = link_warns.get(l_key, 0) + 1
        link_warns[l_key] = w
        if w >= 2:
            try:
                await app.ban_chat_member(cid, uid)
                await app.send_message(cid, f"🔨🔗 {msg.from_user.mention} dobara link daala — **DIRECT BAN!**")
            except Exception:
                pass
        else:
            await msg.reply_text(
                f"⚠️🔗 {msg.from_user.mention}, idhar link mat daal! Ye **1st warning** hai, agli baar daala toh **direct ban** kar dunga! 😤"
            )
        return

    # 3. Normal Gaali -> 2 Warnings, 3rd Ban
    if not admin and text and any(re.search(rf"\b{re.escape(bw)}\b", lower) for bw in NORMAL_BAD_WORDS):
        a_key = (cid, uid)
        w = abuse_warns.get(a_key, 0) + 1
        abuse_warns[a_key] = w
        try:
            await msg.delete()
        except Exception:
            pass
        if w >= 3:
            try:
                await app.ban_chat_member(cid, uid)
                await app.send_message(cid, f"🔨🤬 {msg.from_user.mention} ne 3rd baar gaali di — **DIRECT BAN!**")
            except Exception:
                pass
        else:
            await msg.reply_text(
                f"⚠️🤬 {msg.from_user.mention}, ye **#{w} warning** hai! Agli baar gaali doge toh **direct ban** ho jaoge! 😠"
            )
        return

    # 4. Anti-spam flood (6+ messages in 5 seconds)
    if not admin:
        now_ts = time.time()
        f_key = (cid, uid)
        recent = [t for t in flood_tracker.get(f_key, []) if now_ts - t <= 5.0]
        recent.append(now_ts)
        flood_tracker[f_key] = recent
        if len(recent) >= 6:
            flood_tracker[f_key] = []
            try:
                await msg.delete()
                await msg.reply_text(f"⚡🛑 {msg.from_user.mention}, itna fast spam mat karo! Thoda chill karo 😎")
            except Exception:
                pass
            return

    # 5. Greeting / AI Mention Reply
    if not text.startswith("/"):
        hour = get_ist_now().hour
        if "good morning" in lower and (hour >= 22 or hour < 4):
            await msg.reply_text(
                f"😂🌙 अरे भाई {msg.from_user.first_name}, सुबह तो जा चुकी है, अभी रात है! अभी सो जाओ भाई, **Good Night** बोलते हैं, Good Morning नहीं बोलते! 😴✨"
            )
            return
        if "good morning" in lower:
            await msg.reply_text(f"☀️😎 Good Morning {msg.from_user.mention}! Uth gaya sher? ✨🔥")
            return

        bot_me = await app.get_me()
        mentioned = (bot_me.username and f"@{bot_me.username.lower()}" in lower) or (
            msg.reply_to_message
            and msg.reply_to_message.from_user
            and msg.reply_to_message.from_user.id == bot_me.id
        )
        if mentioned:
            prompt = (
                f"User {msg.from_user.first_name} ne group mein bola: '{text}'. "
                f"Natural, helpful aur cool VIP style mein reply karo."
            )
            ai_out = await ask_ai(prompt)
            await msg.reply_text(ai_out)

# ================= 24/7 KEEP-ALIVE & RUNNER =================
web_app = Flask("miss_love_keep_alive")

@web_app.route("/")
def home():
    return f"👑 MISS LOVE X MUSIC BOT is LIVE! Owner: {OWNER_USERNAME} ✨"

def run_web():
    port = int(os.getenv("PORT", "8080"))
    web_app.run(host="0.0.0.0", port=port, use_reloader=False)

async def start_all():
    Thread(target=run_web, daemon=True).start()
    await app.start()
    await assistant.start()
    await call_py.start()
    asyncio.create_task(daily_broadcast_loop())
    print(f"👑 MISS LOVE X MUSIC BOT started! Owner: {OWNER_USERNAME} ✨")
    await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(start_all())