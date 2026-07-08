# 🇯🇵 DCBot — AI 日語教學 Discord Bot

Local-first、Event-driven 的 AI 學習 Agent，透過自動化工作流程，在不需要雲端常駐服務的情況下，提供每日 AI 輔助日語學習體驗。

## Event-driven Agent Lifecycle
此 Agnet 並非全天候運行，而是被設計為一個本地 AI 代理：它在電腦首次喚醒後自動啟動，執行預定的學習任務，並在系統進入睡眠模式時關閉。這種設計最大限度地減少了閒置資源消耗，也確保了日常學習體驗不會中斷。

## 功能

- **每日自動推播**：抓取 NHK RSS → Gemini 生成 N1 教材 → 發送到指定頻道
- **AI 聊天**：@mention Bot 即可與布加拉提老師對話
- **macOS 整合**：透過 LaunchAgent 開機自動啟動，sleepwatcher 管理睡眠/喚醒
- **斷線重試**：網路未就緒時自動重試連線（最多 10 次）

## 架構

```
PC Wake Event
        │
        ▼
 Launch Discord Bot
        │
        ▼
 Fetch NHK News
        │
        ▼
 Gemini
        │
        ▼
 Discord Push

──────────────

PC Sleep
        │
        ▼
 Shutdown Bot
```

```
bot.py              ← 主程式
start_bot.sh        ← launchd 啟動腳本
sleepwatcher.sh     ← Mac 睡眠/喚醒 → 停止/啟動 Bot
com.dcbot.bot.plist ← LaunchAgent 設定
.env                ← 環境變數（不進 git）
lesson.db           ← 推播記錄（自動建立）
```

## 環境需求

- macOS
- Python 3.10+
- [Homebrew](https://brew.sh)

## 安裝

### 1. Clone 專案

```bash
git clone https://github.com/YOUR_USERNAME/dcbot.git
cd dcbot
```

### 2. 建立 Python 環境

```bash
# 使用 conda
conda create -n dcbot python=3.10 -y
conda activate dcbot

# 或使用 venv
python3 -m venv .venv
source .venv/bin/activate
```

### 3. 安裝套件

```bash
pip install -r requirements.txt
```

### 4. 設定環境變數

```bash
cp .env.example .env
```

編輯 `.env`，填入：

| 變數 | 說明 |
|---|---|
| `DISCORD_TOKEN` | [Discord Developer Portal](https://discord.com/developers/applications) → Bot → Token |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/apikey) → 建立 API Key |
| `OWNER_ID` | 你的 Discord 使用者 ID（開啟開發者模式，右鍵自己 → 複製 ID） |
| `MY_SERVER_ID` | 伺服器 ID（右鍵伺服器名稱 → 複製 ID） |
| `CHANNEL_ID` | 教材推播頻道 ID（右鍵頻道 → 複製 ID） |

### 5. 測試執行

```bash
python bot.py
```

看到 `DISCORD READY` 即代表成功。`Ctrl+C` 停止。

---

## macOS 自動啟動（選用）

### LaunchAgent

1. 編輯 `com.dcbot.bot.plist` 和 `start_bot.sh`，把路徑改成你的實際路徑
2. 安裝 plist：

```bash
cp com.dcbot.bot.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.dcbot.bot.plist
```

### sleepwatcher（睡眠/喚醒自動管理）

```bash
brew install sleepwatcher
brew services start sleepwatcher
```

建立 hook 腳本：

```bash
echo '#!/bin/bash
/path/to/dcbot/sleepwatcher.sh sleep' > ~/.sleep

echo '#!/bin/bash
/path/to/dcbot/sleepwatcher.sh wake' > ~/.wakeup

chmod +x ~/.sleep ~/.wakeup
```

> 將 `/path/to/dcbot/` 替換為你的專案路徑。

---

## 開發

### 修改後重啟

```bash
# 推薦：一鍵 kill + 重啟
launchctl kickstart -k gui/$(id -u)/com.dcbot.bot

# 查看 log
tail -f bot.error.log
```

### 常用指令

```bash
launchctl start com.dcbot.bot        # 手動啟動
launchctl stop com.dcbot.bot         # 手動停止
launchctl list | grep dcbot          # 查看狀態
```

---

## 授權

MIT License

### 版權聲明

本專案中包含之部分台詞、角色名稱及文字內容，其著作權與商標權皆屬原作者 **荒木飛呂彦**、**日本集英社** 及相關版權方所有。本專案僅作學習與非營利用途，不構成任何商業行為。