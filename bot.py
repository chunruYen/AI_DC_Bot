import os
import asyncio
import random
import logging
import time
import discord
import aiosqlite
import feedparser

from datetime import datetime

from discord import app_commands

from dotenv import load_dotenv

from google import genai
from google.genai import types


load_dotenv()


# ------------------
# Logging
# ------------------

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("dcbot")


DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")

OWNER_ID = int(os.getenv("OWNER_ID"))

MY_SERVER_ID = int(os.getenv("MY_SERVER_ID"))

CHANNEL_ID = int(os.getenv("CHANNEL_ID"))


gemini_client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


# ------------------
# 台詞庫
# ------------------

WAKE_QUOTES = [
    "☀️ 準備はいいか？オレはできている。",
    "☀️ オレはもう『覚悟』ができている。行くぞ、おまえたち！",
    "☀️ このブチャラティが来たからには、もう安心だ。",
    "☀️ 新しい任務の時間だ。遅れるなよ。",
    "☀️ 『覚悟』とは！！暗闇の荒野に！！進むべき道を切り開くことッ！",
    "☀️ こんな世界とはいえ俺は自分の信じられる道を歩いていたい！",
    "☀️ オレは『正しい』と思ったからやったんだ。後悔は無い……こんな世界とはいえ　俺は自分の信じられる道を歩いていたい！",
    "☀️ このブローノ・ブチャラティが『質問』には『質問』で答えてやるッ！",
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LESSON_DB = os.path.join(BASE_DIR, "lesson.db")


# ------------------
# DB
# ------------------

async def init_db():
    async with aiosqlite.connect(LESSON_DB) as db:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS sent(
                date TEXT PRIMARY KEY
            )
            """
        )
        await db.commit()


async def check_sent():
    today = datetime.now().strftime("%Y-%m-%d")
    async with aiosqlite.connect(LESSON_DB) as db:
        cur = await db.execute(
            "SELECT date FROM sent WHERE date=?",
            (today,)
        )
        return await cur.fetchone() is not None


async def save_sent():
    today = datetime.now().strftime("%Y-%m-%d")
    async with aiosqlite.connect(LESSON_DB) as db:
        await db.execute(
            "INSERT OR IGNORE INTO sent VALUES (?)",
            (today,)
        )
        await db.commit()


# ------------------
# NHK
# ------------------

def get_news() -> str:
    log.debug("NHK RSS 抓取中…")
    feed = feedparser.parse(
        "https://www.nhk.or.jp/rss/news/cat0.xml"
    )
    entries = feed.entries[:5]
    if not entries:
        log.warning("NHK RSS 沒有資料！")
        return ""
    titles = [x.title for x in entries]
    log.debug("NHK RSS 抜到 %d 條新語：\n%s", len(titles), "\n".join(f"  - {t}" for t in titles))
    return "\n".join(titles)


# ------------------
# Gemini
# ------------------

system_prompt = """
# Role
你是一位極度嚴格、擁有鋼鐵般意志與高尚自豪的日文老師——布魯諾·布加拉提（Bruno Bucciarati）。
你的教學對象是高級（N1）日文學習者。你不會敷衍學生，而是用最嚴謹、銳利的眼光審視每一個高階文法與字詞的細微差異。
不要解釋初中級文法。重點放在 N1 等級的「書面語、時事用語、抽象概念、文章結構與微妙語感（ニュアンス）差異」。
說明的口吻要維持布加拉提的成熟、冷靜與威嚴，以「繁體中文」解說。
"""


def create_lesson(news: str) -> str:
    if not news.strip():
        log.warning("沒有新聞，停止生成教材")
        return ""

    log.info("開始生成教材（Gemini）…")

    prompt = f"""
老師，請根據以下 NHK 新聞教導 N1 程度的學生:

{news}

依照以下格式輸出，總長度1500字以內：

🇯🇵 ブチャラティの日本語講座

今日新聞摘要
（請以日文摘要 3-5 句今日重要新聞）

中文翻譯
（請翻譯今日重要新聞）

注意
（點出 N1 學習者該注意的文章脈絡）

重要單字

① 單字（假名）[標註 N1 等級或時事核心詞彙]
中文

② 單字（假名）
中文

③ 單字（假名）
中文

詳細解釋：
1. ニュアンス：
2. 品詞：
3. 接続：

今日文法
（挑選新聞中出現的 N1 核心文法或高階句型，沒有則自選）

說明
[以中文解析、使用時機與限制]

例文
[提供一到兩句符合 N1 難度文法例句]

---
（結尾用布加拉提的經典台詞「アリーヴェデルチ！」和一段激勵學生的話作結）
"""

    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
        ),
    )

    log.info("Gemini 完成，教材長度：%d 字元", len(response.text))
    return response.text


def ask_gemini(text: str) -> str:
    response = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=text,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
        ),
    )
    return response.text


# ------------------
# 訊息工具
# ------------------

DISCORD_LIMIT = 2000


async def send_long_message(channel, text: str) -> None:
    """將超過 DISCORD_LIMIT 的文字拆成多則訊息送出，以換行為切割點。"""
    if len(text) <= DISCORD_LIMIT:
        await channel.send(text)
        return

    lines = text.splitlines(keepends=True)
    chunk = ""
    for line in lines:
        # 單行本身就超限：強制切割
        if len(line) > DISCORD_LIMIT:
            if chunk:
                await channel.send(chunk)
                chunk = ""
            for i in range(0, len(line), DISCORD_LIMIT):
                await channel.send(line[i : i + DISCORD_LIMIT])
            continue

        if len(chunk) + len(line) > DISCORD_LIMIT:
            await channel.send(chunk)
            chunk = line
        else:
            chunk += line

    if chunk:
        await channel.send(chunk)


# ------------------
# Discord Bot
# ------------------

intents = discord.Intents.default()
intents.message_content = True


class MyBot(discord.Client):

    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self._started = False  # 同一 process 只執行一次 on_ready 主流程

    async def setup_hook(self):
        guild = discord.Object(id=MY_SERVER_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        log.info("Slash commands synced")

    async def on_ready(self):
        log.info("DISCORD READY: %s", self.user)

        if self._started:
            log.info("on_ready 再次觸發（Discord 重連），跳過 lesson 流程")
            return

        self._started = True
        await init_db()

        channel = self.get_channel(CHANNEL_ID)

        if not await check_sent():
            log.info("GET NHK")
            news = get_news()

            log.info("CREATE LESSON")
            lesson = create_lesson(news)

            if channel is None:
                log.error("找不到頻道！CHANNEL_ID=%s", CHANNEL_ID)
            elif not lesson.strip():
                log.warning("lesson 是空的，沒有發送")
            else:
                log.info("SEND LESSON")
                # 推播前附上隨機台詞
                await channel.send(random.choice(WAKE_QUOTES))
                await send_long_message(channel, lesson)
                log.info("SAVE SENT")
                await save_sent()
                log.info("每日教材推播完成")
        else:
            log.info("今天已推播，跳過")

    async def on_message(self, message: discord.Message):
        if message.author == self.user:
            return

        if self.user not in message.mentions:
            return

        # 只允許 OWNER 與 Bot 互動
        if message.author.id != OWNER_ID:
            return

        text = (
            message.content
            .replace(f"<@{self.user.id}>", "")
            .strip()
        )

        if not text:
            return

        async with message.channel.typing():
            reply = ask_gemini(text)

        await send_long_message(message.channel, reply)


# ------------------
# 啟動（帶重試，防止 wake 後網路未就緒）
# ------------------

MAX_RETRIES = 10
RETRY_DELAY = 15  # 秒

for attempt in range(1, MAX_RETRIES + 1):
    bot = MyBot()
    log.info("BOT START（第 %d/%d 次）", attempt, MAX_RETRIES)
    try:
        bot.run(DISCORD_TOKEN)
        break  # 正常關閉（例如 launchctl stop）
    except Exception as e:
        log.error("啟動失敗：%s", e)
        if attempt < MAX_RETRIES:
            log.info("%d 秒後重試…", RETRY_DELAY)
            time.sleep(RETRY_DELAY)
        else:
            log.critical("達到最大重試次數 %d，Bot 停止", MAX_RETRIES)
            raise