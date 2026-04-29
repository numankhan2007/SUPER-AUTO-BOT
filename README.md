# ⚡ SUPER-AUTO-BOT — Instagram Group Chat AI Bot

> **Shadow System v2** — An AI-powered Instagram group chat bot that responds to @mentions,
> generates images, welcomes new members, and enforces group rules.

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────┐
│              SUPER-AUTO-BOT                      │
│                                                  │
│  ┌──────────┐   ┌──────────┐   ┌──────────────┐ │
│  │ Instagram │◄──│ Message  │──►│ Command      │ │
│  │ Listener  │   │ Parser   │   │ Router       │ │
│  └──────────┘   └──────────┘   └──────┬───────┘ │
│       ▲                               │         │
│       │                    ┌──────────┼────────┐│
│       │                    ▼          ▼        ▼││
│  ┌────┴─────┐   ┌─────────┐  ┌───────┐ ┌─────┐││
│  │ Session  │   │ Gemini  │  │Pollin.│ │Rules│││
│  │ Manager  │   │ AI      │  │ Image │ │Wlcm │││
│  └──────────┘   └─────────┘  └───────┘ └─────┘││
│                                                 │
│  ┌──────────┐   ┌──────────┐   ┌──────────────┐│
│  │ Rate     │   │ Anti-Ban │   │ Session      ││
│  │ Limiter  │   │ System   │   │ Recovery     ││
│  └──────────┘   └──────────┘   └──────────────┘│
└──────────────────────────────────────────────────┘
```

## 🔧 Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.11+ |
| Instagram API | `instagrapi` (private API client) |
| AI Engine | Google Gemini 2.0 Flash (REST API) |
| Image Gen | Pollinations.ai (free, no API key) |
| Session Storage | Local JSON file (encrypted) |
| Deployment | VPS / Local machine / Docker |
| Process Manager | `systemd` or `pm2` or `screen` |

## 📁 Project Structure

```
SUPER-AUTO-BOT/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Entry point — starts the bot
│   ├── instagram_client.py  # Login, session management, message polling
│   ├── message_handler.py   # Parse messages, detect @mentions
│   ├── command_router.py    # Route commands to handlers
│   ├── ai_engine.py         # Gemini API calls
│   ├── image_gen.py         # Pollinations.ai image generation
│   ├── welcome_system.py    # New member detection + welcome messages
│   ├── rate_limiter.py      # Anti-ban rate limiting
│   └── config.py            # Configuration loader
├── config/
│   ├── .env.example          # Environment variables template
│   └── settings.yaml         # Bot behavior settings
├── data/
│   ├── session.json          # Instagram login session (auto-generated)
│   └── seen_messages.json    # Dedup tracker (auto-generated)
├── prompts/                  # Build prompts (this documentation)
│   ├── 01_PROJECT_SETUP.md
│   ├── 02_INSTAGRAM_CONNECTION.md
│   ├── 03_GROUP_CHAT_LISTENER.md
│   ├── 04_GEMINI_AI_ENGINE.md
│   ├── 05_IMAGE_GENERATION.md
│   ├── 06_WELCOME_SYSTEM.md
│   ├── 07_COMMAND_ROUTER.md
│   ├── 08_SAFETY_AND_ANTIBAN.md
│   ├── 09_DEPLOYMENT.md
│   └── 10_MAINTENANCE.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## 🚀 Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/YOUR_USERNAME/SUPER-AUTO-BOT.git
cd SUPER-AUTO-BOT

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure
cp .env.example .env
# Edit .env with your credentials

# 5. Run
python -m bot.main
```

## ⚠️ Disclaimer

This bot uses Instagram's private (unofficial) API via the `instagrapi` library.
This is **not endorsed by Meta/Instagram**. Use at your own risk.
Use a **dedicated bot account**, not your personal account.

## 📚 Build Prompts

Follow the prompts in the `prompts/` directory in order (01 → 10) to build,
configure, and deploy the bot from scratch.
