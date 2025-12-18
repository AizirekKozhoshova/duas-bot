# Дуа на Каждый День - Telegram Bot

A Telegram bot that provides daily Islamic prayers (duas) in Arabic, transliteration, and Russian translation.

## Features

- 🌅 Morning prayers
- 🌇 Evening prayers
- 🍽️ Prayers before eating
- 😴 Prayers before sleep
- 📖 Random duas
- 🕋 Daily zikr (Islamic remembrance)
- 📚 Comprehensive Islamic reference material

## Setup

1. **Get a Telegram Bot Token**
   - Talk to [@BotFather](https://t.me/botfather) on Telegram
   - Create a new bot and copy your token

2. **Set Environment Variable**
   ```
   TELEGRAM_BOT_TOKEN=your_token_here
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Bot**
   ```bash
   python bot.py
   ```

## Usage

- Open Telegram and search for your bot
- Send `/start` to see the main menu
- Use inline buttons to navigate between categories
- All duas are sourced from authentic Islamic sources (Quran, Hadith collections)

## Structure

- `bot.py` - Main bot application
- `requirements.txt` - Python dependencies
- All duas are stored in the `DUAS_DATABASE` dictionary

## Categories

- **Утро (Morning)** - Morning duas for daily blessings
- **Вечер (Evening)** - Evening duas for protection and gratitude
- **Еда (Food)** - Duas before and after meals
- **Сон (Sleep)** - Duas before sleeping
- **Общие (General)** - General Islamic remembrance

## Languages

All prayers are provided in:
- Arabic text
- Transliteration (Russian phonetic)
- Russian translation
- With authentic sources cited

---

**Note:** Currently the bot token is hardcoded. For production use, move it to an environment variable.
