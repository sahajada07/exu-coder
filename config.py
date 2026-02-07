# -*- coding: utf-8 -*-
# 📄 config.py - All configurations for hosting

import os
from datetime import timedelta

# ==================== BOT CREDENTIALS ====================
TOKEN = '8578312139:AAEANvgPFNIGEEfPvlgn3QvvemnvIcppPEo'
OWNER_ID = 6678577936
ADMIN_ID = 6678577936
YOUR_USERNAME = '@developer_apon'
UPDATE_CHANNEL = 'https://t.me/fftigerteamguild'
BOT_USERNAME = '@apon_hosting_bot'  # Change this

# ==================== CHANNEL CONFIG ====================
# Required Channels (Users must join these)
REQUIRED_CHANNELS = [
    "@developer_apon_07",
    "@fftigerteamguild"
]

# Admin Channels (Can be added/removed by admin)
ADMIN_CHANNELS = []

# ==================== PATH CONFIG ====================
# Base directory (for hosting compatibility)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Folder paths (will be auto-created)
UPLOAD_BOTS_DIR = os.path.join(BASE_DIR, 'upload_bots')
IROTECH_DIR = os.path.join(BASE_DIR, 'inf')
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
IMAGES_DIR = os.path.join(BASE_DIR, 'images')
TEMP_DIR = os.path.join(BASE_DIR, 'temp')

# Database path
DATABASE_PATH = os.path.join(IROTECH_DIR, 'bot_data.db')

# ==================== UPLOAD LIMITS ====================
FREE_USER_LIMIT = 10
SUBSCRIBED_USER_LIMIT = 15
ADMIN_LIMIT = 999
OWNER_LIMIT = float('inf')

# ==================== SUBSCRIPTION PLANS ====================
SUBSCRIPTION_PLANS = {
    'weekly': timedelta(days=7),
    'monthly': timedelta(days=30),
    'premium': timedelta(days=365)
}

# ==================== TELEGRAM MODULES MAPPING ====================
TELEGRAM_MODULES = {
    'telebot': 'pytelegrambotapi',
    'telegram': 'python-telegram-bot',
    'pyrogram': 'pyrogram',
    'telethon': 'telethon',
    'aiogram': 'aiogram',
    'PIL': 'Pillow',
    'cv2': 'opencv-python',
    'sklearn': 'scikit-learn',
    'bs4': 'beautifulsoup4',
    'dotenv': 'python-dotenv',
    'yaml': 'pyyaml',
    'aiohttp': 'aiohttp',
    'numpy': 'numpy',
    'pandas': 'pandas',
    'requests': 'requests',
    'flask': 'flask',
    'django': 'django',
    'fastapi': 'fastapi',
}

# ==================== HOSTING CONFIG ====================
# Flask keep-alive port (for hosting platforms)
PORT = int(os.environ.get("PORT", 8080))
HOST = '0.0.0.0'

# Logging configuration
LOG_LEVEL = 'INFO'
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# ==================== BOT SETTINGS ====================
# Polling timeout settings
POLLING_TIMEOUT = 60
LONG_POLLING_TIMEOUT = 30

# Maximum file size (10MB)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

# Allowed file extensions
ALLOWED_EXTENSIONS = ['py', 'js', 'zip', 'json', 'txt', 'env', 'yml', 'yaml']

# Animation settings
ANIMATION_DURATION = 2
ANIMATION_STEPS = 4

# ==================== SECURITY ====================
# Restricted commands for admin only
ADMIN_COMMANDS = ['broadcast', 'lock', 'unlock', 'addadmin', 'removeadmin', 
                  'stopall', 'addchannel', 'removechannel']

# ==================== MESSAGES ====================
WELCOME_MESSAGE = """
╔══════════════════════════════════════╗
║    🤖 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 🦁                 ║
╠══════════════════════════════════════╣
║  👋 Welcome to EXU CODER Bot!        ║
║  📤 Upload & Host your bot files     ║
║  🚀 Run Python & Node.js scripts     ║
║  📊 Monitor your running bots        ║
║  💾 Manage files easily              ║
╚══════════════════════════════════════╝
"""

HELP_MESSAGE = """
📚 <b>EXU CODER HELP GUIDE</b> 📚

<b>🤖 Bot Features:</b>
• 📤 Upload Python/JS files
• 🚀 Run scripts automatically
• 📊 Monitor running bots
• 💾 Manage files easily

<b>🔧 Common Commands:</b>
• /start - Start bot
• /help - This message
• /files - View your files
• /stats - Bot statistics
• /speed - Check bot speed

<b>📞 Contact:</b> {YOUR_USERNAME}
"""

# ==================== EMOJI CONSTANTS ====================
EMOJIS = {
    'bot': '🤖',
    'lion': '🦁',
    'loading': '⚙️',
    'success': '✅',
    'error': '❌',
    'warning': '⚠️',
    'upload': '📤',
    'download': '📥',
    'file': '📄',
    'folder': '📁',
    'running': '🟢',
    'stopped': '🔴',
    'cpu': '🖥️',
    'memory': '🧠',
    'disk': '💾',
    'uptime': '⏱️',
    'user': '👤',
    'admin': '👑',
    'channel': '📢',
    'lock': '🔒',
    'unlock': '🔓',
    'stats': '📊',
    'speed': '⚡',
    'subscribe': '💳',
    'broadcast': '📢',
    'contact': '📞'
}

print("✅ Config.py loaded successfully!")