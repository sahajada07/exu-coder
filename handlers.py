# -*- coding: utf-8 -*-
# 📄 handlers.py - All message and command handlers

import os
import time
import tempfile
import zipfile
import shutil
import subprocess
import sys
import re
import threading
from datetime import datetime, timedelta

import telebot
from telebot import types
import psutil

from config import *
from keyboard import *
from utils import *
from database import *

# Global bot instance (will be set from app.py)
bot = None

# ==================== GLOBAL DATA STRUCTURES ====================

# These will be imported from app.py
bot_scripts = {}
user_subscriptions = {}
user_files = {}
admin_ids = set()
active_users = set()
bot_locked = False
bot_start_time = datetime.now()

# ==================== COMMAND HANDLERS ====================

def handle_start_command(message):
    """Handle /start command"""
    user_id = message.from_user.id
    username = message.from_user.username or "Unknown"
    first_name = message.from_user.first_name or ""
    last_name = message.from_user.last_name or ""
    
    # Check channel membership
    not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
    if not_joined:
        text, markup = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
        if text and markup:
            bot.send_message(message.chat.id, text, parse_mode='HTML', reply_markup=markup)
            return
    
    # Save user to database
    active_users.add(user_id)
    save_active_user(user_id, username, first_name, last_name)
    log_action(user_id, "START", "Started the bot")
    
    # Check if bot is locked
    if bot_locked and user_id != OWNER_ID and user_id not in admin_ids:
        bot.reply_to(message, "🔒 𝐁𝐨𝐭 𝐢𝐬 𝐜𝐮𝐫𝐫𝐞𝐧𝐭𝐥𝐲 𝐥𝐨𝐜𝐤𝐞𝐝.")
        return
    
    # Send welcome
    welcome_image_path = create_welcome_image()
    if welcome_image_path and os.path.exists(welcome_image_path):
        try:
            with open(welcome_image_path, 'rb') as photo:
                bot.send_photo(message.chat.id, photo, caption="✨ 𝐖𝐞𝐥𝐜𝐨𝐦𝐞 𝐭𝐨 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑!")
        except Exception as e:
            logger.error(f"Error sending welcome image: {e}")
    
    # Get user info
    file_count = get_user_file_count(user_id)
    limit = get_user_file_limit(user_id)
    
    # Determine user status
    if user_id == OWNER_ID:
        status = "👑 𝐎𝐰𝐧𝐞𝐫"
    elif user_id in admin_ids:
        status = "⭐ 𝐀𝐝𝐦𝐢𝐧"
    elif user_id in user_subscriptions and user_subscriptions[user_id].get('is_active', False):
        status = "🌟 𝐏𝐫𝐞𝐦𝐢𝐮𝐦"
    else:
        status = "👤 𝐅𝐫𝐞𝐞"
    
    welcome_text = f"""
╔══════════════════════════════════════╗
║    🤖 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 🦁</b>                 ║
╠══════════════════════════════════════╣
║
║  👋 𝐖𝐞𝐥𝐜𝐨𝐦𝐞, <b>{message.from_user.first_name}</b>!
║
║  📤 𝐔𝐩𝐥𝐨𝐚𝐝 & 𝐇𝐨𝐬𝐭 𝐲𝐨𝐮𝐫 𝐛𝐨𝐭 𝐟𝐢𝐥𝐞𝐬
║  🚀 𝐑𝐮𝐧 𝐏𝐲𝐭𝐡𝐨𝐧 & 𝐍𝐨𝐝𝐞.𝐣𝐬 𝐬𝐜𝐫𝐢𝐩𝐭𝐬
║  📊 𝐌𝐨𝐧𝐢𝐭𝐨𝐫 𝐲𝐨𝐮𝐫 𝐫𝐮𝐧𝐧𝐢𝐧𝐠 𝐛𝐨𝐭𝐬
║  💾 𝐌𝐚𝐧𝐚𝐠𝐞 𝐲𝐨𝐮𝐫 𝐟𝐢𝐥𝐞𝐬 𝐞𝐚𝐬𝐢𝐥𝐲
║
╠══════════════════════════════════════╣
║  📌 <b>𝐘𝐨𝐮𝐫 𝐋𝐢𝐦𝐢𝐭𝐬:</b>
║  📁 𝐅𝐢𝐥𝐞𝐬: {file_count}/{int(limit) if limit != float('inf') else '∞'}
║  💳 𝐒𝐭𝐚𝐭𝐮𝐬: {status}
║
╚══════════════════════════════════════╝
𝐔𝐬𝐞 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧𝐬 𝐛𝐞𝐥𝐨𝐰 𝐭𝐨 𝐧𝐚𝐯𝐢𝐠𝐚𝐭𝐞! ⬇️
"""
    
    send_animated_message(bot, message.chat.id, welcome_text, "loading", 2)
    bot.send_message(
        message.chat.id, 
        "𝐂𝐡𝐨𝐨𝐬𝐞 𝐚𝐧 𝐨𝐩𝐭𝐢𝐨𝐧:", 
        reply_markup=get_main_keyboard(user_id, is_admin=user_id in admin_ids, is_owner=user_id == OWNER_ID)
    )

def handle_help_command(message):
    """Handle /help command"""
    help_text = HELP_MESSAGE.format(YOUR_USERNAME=YOUR_USERNAME)
    bot.send_message(message.chat.id, help_text, parse_mode='HTML')

def handle_stats_command(message):
    """Handle /stats command"""
    user_id = message.from_user.id
    
    # Check channel membership
    not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
    if not_joined:
        text, markup = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
        if text and markup:
            bot.send_message(message.chat.id, text, parse_mode='HTML', reply_markup=markup)
            return
    
    msg = send_spinner_animation(bot, message.chat.id, "𝐆𝐚𝐭𝐡𝐞𝐫𝐢𝐧𝐠 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐬𝐭𝐚𝐭𝐬...", 2)
    stats_text = create_system_stats_message()
    
    try:
        bot.edit_message_text(stats_text, message.chat.id, msg.message_id, parse_mode='HTML')
    except:
        bot.send_message(message.chat.id, stats_text, parse_mode='HTML')

def handle_speed_command(message):
    """Handle /speed command"""
    user_id = message.from_user.id
    
    # Check channel membership
    not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
    if not_joined:
        text, markup = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
        if text and markup:
            bot.send_message(message.chat.id, text, parse_mode='HTML', reply_markup=markup)
            return
    
    msg = send_spinner_animation(bot, message.chat.id, "𝐓𝐞𝐬𝐭𝐢𝐧𝐠 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐬𝐩𝐞𝐞𝐝...", 2)
    
    start_time = time.time()
    # Simulate some work
    time.sleep(0.1)
    latency = (time.time() - start_time) * 1000
    
    cpu = psutil.cpu_percent()
    memory = psutil.virtual_memory().percent
    
    speed_text = f"""
╔══════════════════════════════════════╗
║        ⚡ <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐒𝐏𝐄𝐄𝐃</b> ⚡        ║
╠══════════════════════════════════════╣
║
║  🏓 <b>𝐋𝐚𝐭𝐞𝐧𝐜𝐲:</b> {latency:.2f}𝐦𝐬
║  🖥️ <b>𝐂𝐏𝐔:</b> {cpu}%
║  🧠 <b>𝐌𝐞𝐦𝐨𝐫𝐲:</b> {memory}%
║  ⏱️ <b>𝐔𝐩𝐭𝐢𝐦𝐞:</b> {get_uptime()}
║
║  {'🟢 𝐄𝐱𝐜𝐞𝐥𝐥𝐞𝐧𝐭!' if latency < 100 else '🟡 𝐆𝐨𝐨𝐝' if latency < 500 else '🔴 𝐒𝐥𝐨𝐰'}
║
╚══════════════════════════════════════╝
"""
    
    try:
        bot.edit_message_text(speed_text, message.chat.id, msg.message_id, parse_mode='HTML')
    except:
        bot.send_message(message.chat.id, speed_text, parse_mode='HTML')

def handle_running_command(message):
    """Show running bots"""
    user_id = message.from_user.id
    
    # Check channel membership
    not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
    if not_joined:
        text, markup = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
        if text and markup:
            bot.send_message(message.chat.id, text, parse_mode='HTML', reply_markup=markup)
            return
    
    msg = send_spinner_animation(bot, message.chat.id, "𝐅𝐞𝐭𝐜𝐡𝐢𝐧𝐠 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐛𝐨𝐭𝐬...", 1)
    
    running_bots = []
    for script_key, info in bot_scripts.items():
        if is_process_running(info.get('process')):
            # Check if user has permission to see this bot
            if user_id == OWNER_ID or user_id in admin_ids or info.get('user_id') == user_id:
                uptime = datetime.now() - info.get('start_time', datetime.now())
                running_bots.append({
                    'key': script_key,
                    'file': info.get('file_name', 'Unknown'),
                    'user': info.get('user_id', 'Unknown'),
                    'pid': info.get('process', {}).pid if info.get('process') else 'N/A',
                    'uptime': str(uptime).split('.')[0],
                    'type': info.get('type', 'python')
                })
    
    if running_bots:
        text = """
╔══════════════════════════════════════╗
║      🟢 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐁𝐎𝐓𝐒</b> 🟢           ║
╠══════════════════════════════════════╣
"""
        for i, bot_info in enumerate(running_bots, 1):
            text += f"""║ {i}. 📄 <code>{bot_info['file'][:20]}</code>
║    👤 𝐔𝐬𝐞𝐫: {bot_info['user']}
║    🆔 𝐏𝐈𝐃: {bot_info['pid']}
║    🏷️ 𝐓𝐲𝐩𝐞: {bot_info['type'].upper()}
║    ⏱️ 𝐔𝐩𝐭𝐢𝐦𝐞: {bot_info['uptime']}
║ ──────────────────────────────────
"""
        text += "╚══════════════════════════════════════╝"
    else:
        text = """
╔══════════════════════════════════════╗
║      🔴 <b>𝐍𝐎 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐁𝐎𝐓𝐒</b> 🔴        ║
╠══════════════════════════════════════╣
║
║  𝐍𝐨 𝐬𝐜𝐫𝐢𝐩𝐭𝐬 𝐚𝐫𝐞 𝐜𝐮𝐫𝐫𝐞𝐧𝐭𝐥𝐲 𝐫𝐮𝐧𝐧𝐢𝐧𝐠.
║  𝐔𝐩𝐥𝐨𝐚𝐝 𝐚 𝐟𝐢𝐥𝐞 𝐚𝐧𝐝 𝐫𝐮𝐧 𝐢𝐭!
║
╚══════════════════════════════════════╝
"""
    
    try:
        bot.edit_message_text(text, message.chat.id, msg.message_id, parse_mode='HTML')
    except:
        bot.send_message(message.chat.id, text, parse_mode='HTML')

def handle_channels_command(message):
    """Show channel information (admin only)"""
    user_id = message.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.reply_to(message, "❌ 𝐀𝐝𝐦𝐢𝐧 𝐨𝐧𝐥𝐲!")
        return
    
    channels_text = f"""
╔══════════════════════════════════════╗
║      📢 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑: CHANNELS</b> 📢     ║
╠══════════════════════════════════════╣
║
║  <b>Required Channels ({len(REQUIRED_CHANNELS)}):</b>
"""
    
    for i, channel in enumerate(REQUIRED_CHANNELS, 1):
        channels_text += f"║  {i}. {channel}\n"
    
    channels_text += f"""
║
║  <b>Admin Channels ({len(ADMIN_CHANNELS)}):</b>
"""
    
    for i, channel in enumerate(ADMIN_CHANNELS, 1):
        channels_text += f"║  {i}. {channel}\n"
    
    channels_text += """║
╠══════════════════════════════════════╣
║  <b>Commands:</b>
║  • /addchannel @channel - Add channel
║  • /removechannel @channel - Remove
║
╚══════════════════════════════════════╝
"""
    
    bot.send_message(
        message.chat.id, 
        channels_text, 
        parse_mode='HTML', 
        reply_markup=get_channel_management_keyboard()
    )

# ==================== TEXT MESSAGE HANDLERS ====================

def handle_text_message(message):
    """Handle text messages (button presses)"""
    user_id = message.from_user.id
    text = message.text.strip()
    
    # Save user activity
    save_active_user(
        user_id, 
        message.from_user.username, 
        message.from_user.first_name, 
        message.from_user.last_name
    )
    
    # Check channel membership for non-admin commands
    if text not in ["👑 Admin Panel", "🔒 Lock Bot", "📢 Broadcast", "💳 Subscriptions"]:
        not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
        if not_joined:
            verification_msg = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
            if verification_msg:
                msg_text, markup = verification_msg
                bot.send_message(message.chat.id, msg_text, parse_mode='HTML', reply_markup=markup)
                return
    
    # Check if bot is locked
    if bot_locked and user_id not in admin_ids and user_id != OWNER_ID:
        bot.reply_to(message, "🔒 𝐁𝐨𝐭 𝐢𝐬 𝐥𝐨𝐜𝐤𝐞𝐝!")
        return
    
    # Route text commands
    if text == "📢 Updates Channel":
        show_updates_channel(message)
    elif text == "📤 Upload File":
        handle_upload_request(message)
    elif text == "📂 Check Files":
        show_user_files(message)
    elif text == "🟢 Running Bots" or text == "🟢 My Running Bots":
        handle_running_command(message)
    elif text == "⚡ Bot Speed":
        handle_speed_command(message)
    elif text == "📊 Statistics" or text == "📊 My Stats":
        handle_stats_command(message)
    elif text == "💳 Subscriptions":
        show_subscriptions(message)
    elif text == "📢 Broadcast":
        handle_broadcast_request(message)
    elif text == "🔒 Lock Bot":
        handle_lock_bot(message)
    elif text == "👑 Admin Panel":
        show_admin_panel(message)
    elif text == "📞 Contact Owner":
        bot.send_message(
            message.chat.id, 
            f"📞 𝐂𝐨𝐧𝐭𝐚𝐜𝐭: {YOUR_USERNAME}\n📢 𝐂𝐡𝐚𝐧𝐧𝐞𝐥: {UPDATE_CHANNEL}"
        )
    else:
        # Unknown command
        bot.reply_to(
            message, 
            f"❌ 𝐔𝐧𝐤𝐧𝐨𝐰𝐧 𝐜𝐨𝐦𝐦𝐚𝐧𝐝. 𝐔𝐬𝐞 𝐭𝐡𝐞 𝐛𝐮𝐭𝐭𝐨𝐧𝐬 𝐛𝐞𝐥𝐨𝐰 𝐨𝐫 /help 𝐟𝐨𝐫 𝐚𝐬𝐬𝐢𝐬𝐭𝐚𝐧𝐜𝐞.",
            reply_markup=get_main_keyboard(
                user_id, 
                is_admin=user_id in admin_ids, 
                is_owner=user_id == OWNER_ID
            )
        )

def show_updates_channel(message):
    """Show updates channel information"""
    channels_text = f"""
╔══════════════════════════════════════╗
║      📢 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐂𝐇𝐀𝐍𝐍𝐄𝐋𝐒</b> 📢     ║
╠══════════════════════════════════════╣
║
║  <b>Main Channel:</b>
║  {UPDATE_CHANNEL}
║
║  <b>Required Channels:</b>
"""
    for i, channel in enumerate(REQUIRED_CHANNELS, 1):
        channels_text += f"║  {i}. {channel}\n"
    
    channels_text += """║
║  📌 𝐉𝐨𝐢𝐧 𝐚𝐥𝐥 𝐜𝐡𝐚𝐧𝐧𝐞𝐥𝐬 𝐭𝐨 𝐮𝐬𝐞 𝐛𝐨𝐭!
║
╚══════════════════════════════════════╝
"""
    bot.send_message(message.chat.id, channels_text, parse_mode='HTML')

def handle_upload_request(message):
    """Handle upload file request"""
    user_id = message.from_user.id
    
    current_count = get_user_file_count(user_id)
    limit = get_user_file_limit(user_id)
    
    if current_count >= limit:
        bot.reply_to(
            message, 
            f"❌ 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭 𝐫𝐞𝐚𝐜𝐡𝐞𝐝! ({current_count}/{int(limit) if limit != float('inf') else '∞'})"
        )
        return
    
    bot.reply_to(
        message,
        f"""
📤 <b>𝐔𝐩𝐥𝐨𝐚𝐝 𝐅𝐢𝐥𝐞</b>
        
𝐒𝐞𝐧𝐝 𝐦𝐞 𝐚 𝐟𝐢𝐥𝐞 (.𝐩𝐲, .𝐣𝐬, .𝐳𝐢𝐩, .𝐣𝐬𝐨𝐧, .𝐭𝐱𝐭)
        
𝐂𝐮𝐫𝐫𝐞𝐧𝐭 𝐟𝐢𝐥𝐞𝐬: {current_count}/{int(limit) if limit != float('inf') else '∞'}
        
𝐌𝐚𝐱 𝐟𝐢𝐥𝐞 𝐬𝐢𝐳𝐞: 𝟏𝟎𝐌𝐁
        """,
        parse_mode='HTML'
    )

def show_user_files(message):
    """Show user's files"""
    user_id = message.from_user.id
    
    files = get_user_files(user_id)
    
    if not files:
        bot.reply_to(
            message,
            """
📂 <b>𝐘𝐨𝐮𝐫 𝐅𝐢𝐥𝐞𝐬</b>
            
𝐍𝐨 𝐟𝐢𝐥𝐞𝐬 𝐟𝐨𝐮𝐧𝐝.
𝐔𝐩𝐥𝐨𝐚𝐝 𝐬𝐨𝐦𝐞 𝐟𝐢𝐥𝐞𝐬 𝐭𝐨 𝐠𝐞𝐭 𝐬𝐭𝐚𝐫𝐭𝐞𝐝!
            """,
            parse_mode='HTML'
        )
        return
    
    # Show first 5 files with pagination
    files_text = f"""
📂 <b>𝐘𝐨𝐮𝐫 𝐅𝐢𝐥𝐞𝐬 ({len(files)} 𝐭𝐨𝐭𝐚𝐥)</b>
    
"""
    for i, file_info in enumerate(files[:5], 1):
        file_size = format_size(file_info['file_size']) if file_info['file_size'] > 0 else "Unknown"
        upload_time = file_info['upload_time'][:16].replace('T', ' ')
        
        files_text += f"{i}. <code>{file_info['file_name']}</code>\n"
        files_text += f"   📦 {file_size} | 📅 {upload_time}\n\n"
    
    if len(files) > 5:
        files_text += f"... 𝐚𝐧𝐝 {len(files) - 5} 𝐦𝐨𝐫𝐞 𝐟𝐢𝐥𝐞𝐬"
    
    # Create inline keyboard with file actions
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Add first file with actions
    if files:
        first_file = files[0]
        markup.add(
            types.InlineKeyboardButton(
                f"📄 {first_file['file_name'][:15]}",
                callback_data=f"file_{first_file['file_name']}"
            )
        )
    
    # Add navigation if more files
    if len(files) > 1:
        markup.add(
            types.InlineKeyboardButton("⬅️ Previous", callback_data="files_prev_0"),
            types.InlineKeyboardButton("Next ➡️", callback_data="files_next_0")
        )
    
    markup.add(types.InlineKeyboardButton("📤 Upload More", callback_data="upload_more"))
    
    bot.send_message(
        message.chat.id, 
        files_text, 
        parse_mode='HTML',
        reply_markup=markup
    )

def show_subscriptions(message):
    """Show subscription information"""
    user_id = message.from_user.id
    
    subscription = get_subscription(user_id)
    
    if subscription and subscription.get('is_active'):
        expiry_date = subscription['expiry_date']
        days_left = (expiry_date - datetime.now()).days
        
        sub_text = f"""
╔══════════════════════════════════════╗
║      💳 <b>𝐒𝐔𝐁𝐒𝐂𝐑𝐈𝐏𝐓𝐈𝐎𝐍 𝐒𝐓𝐀𝐓𝐔𝐒</b> 💳     ║
╠══════════════════════════════════════╣
║
║  ✅ <b>𝐀𝐜𝐭𝐢𝐯𝐞 𝐒𝐮𝐛𝐬𝐜𝐫𝐢𝐩𝐭𝐢𝐨𝐧</b>
║
║  📅 𝐏𝐥𝐚𝐧: {subscription['plan_type'].upper()}
║  📆 𝐄𝐱𝐩𝐢𝐫𝐞𝐬: {expiry_date.strftime('%d %B %Y')}
║  ⏳ 𝐃𝐚𝐲𝐬 𝐥𝐞𝐟𝐭: {days_left}
║
║  📁 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭: {SUBSCRIBED_USER_LIMIT}
║
╚══════════════════════════════════════╝
        """
    else:
        sub_text = f"""
╔══════════════════════════════════════╗
║      💳 <b>𝐒𝐔𝐁𝐒𝐂𝐑𝐈𝐏𝐓𝐈𝐎𝐍 𝐏𝐋𝐀𝐍𝐒</b> 💳      ║
╠══════════════════════════════════════╣
║
║  🔓 <b>𝐅𝐫𝐞𝐞 𝐏𝐥𝐚𝐧</b>
║  📁 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭: {FREE_USER_LIMIT}
║
║  ────────────────────────
║
║  💰 <b>𝐖𝐞𝐞𝐤𝐥𝐲 𝐏𝐥𝐚𝐧</b> - ৳𝟓𝟎
║  📁 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭: {SUBSCRIBED_USER_LIMIT}
║  ⏳ 𝐃𝐮𝐫𝐚𝐭𝐢𝐨𝐧: 𝟕 𝐝𝐚𝐲𝐬
║
║  💰 <b>𝐌𝐨𝐧𝐭𝐡𝐥𝐲 𝐏𝐥𝐚𝐧</b> - ৳𝟏𝟓𝟎
║  📁 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭: {SUBSCRIBED_USER_LIMIT}
║  ⏳ 𝐃𝐮𝐫𝐚𝐭𝐢𝐨𝐧: 𝟑𝟎 𝐝𝐚𝐲𝐬
║
║  💰 <b>𝐏𝐫𝐞𝐦𝐢𝐮𝐦 𝐏𝐥𝐚𝐧</b> - ৳𝟏𝟎𝟎𝟎
║  📁 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭: {SUBSCRIBED_USER_LIMIT}
║  ⏳ 𝐃𝐮𝐫𝐚𝐭𝐢𝐨𝐧: 𝟑𝟔𝟓 𝐝𝐚𝐲𝐬
║
╚══════════════════════════════════════╝
        
𝐂𝐨𝐧𝐭𝐚𝐜𝐭 {YOUR_USERNAME} 𝐟𝐨𝐫 𝐬𝐮𝐛𝐬𝐜𝐫𝐢𝐩𝐭𝐢𝐨𝐧.
        """
    
    bot.send_message(
        message.chat.id, 
        sub_text, 
        parse_mode='HTML',
        reply_markup=get_subscription_plans_keyboard()
    )

def handle_broadcast_request(message):
    """Handle broadcast request (admin only)"""
    user_id = message.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.reply_to(message, "❌ 𝐀𝐝𝐦𝐢𝐧 𝐨𝐧𝐥𝐲!")
        return
    
    bot.reply_to(
        message,
        """
📢 <b>𝐁𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭 𝐌𝐞𝐬𝐬𝐚𝐠𝐞</b>
        
𝐒𝐞𝐧𝐝 𝐭𝐡𝐞 𝐦𝐞𝐬𝐬𝐚𝐠𝐞 𝐲𝐨𝐮 𝐰𝐚𝐧𝐭 𝐭𝐨 𝐛𝐫𝐨𝐚𝐝𝐜𝐚𝐬𝐭.
𝐘𝐨𝐮 𝐜𝐚𝐧 𝐮𝐬𝐞 𝐇𝐓𝐌𝐋 𝐟𝐨𝐫𝐦𝐚𝐭𝐭𝐢𝐧𝐠.
        
𝐖𝐚𝐫𝐧𝐢𝐧𝐠: 𝐓𝐡𝐢𝐬 𝐰𝐢𝐥𝐥 𝐬𝐞𝐧𝐝 𝐭𝐨 𝐚𝐥𝐥 𝐮𝐬𝐞𝐫𝐬!
        """,
        parse_mode='HTML'
    )
    # The actual broadcast will be handled in the next message

def handle_lock_bot(message):
    """Lock/unlock bot (admin only)"""
    user_id = message.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.reply_to(message, "❌ 𝐀𝐝𝐦𝐢𝐧 𝐨𝐧𝐥𝐲!")
        return
    
    global bot_locked
    bot_locked = not bot_locked
    
    status = "🔒 𝐋𝐎𝐂𝐊𝐄𝐃" if bot_locked else "🔓 𝐔𝐍𝐋𝐎𝐂𝐊𝐄𝐃"
    action = "locked" if bot_locked else "unlocked"
    
    bot.reply_to(message, f"✅ 𝐁𝐨𝐭 {status}")
    log_action(user_id, f"BOT_{action.upper()}", f"Bot {action}")

def show_admin_panel(message):
    """Show admin panel"""
    user_id = message.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.reply_to(message, "❌ 𝐀𝐝𝐦𝐢𝐧 𝐨𝐧𝐥𝐲!")
        return
    
    total_users = count_active_users()
    active_subs = len([u for u, d in user_subscriptions.items() if d.get('is_active', False)])
    running_bots = len([k for k, v in bot_scripts.items() if is_process_running(v.get('process'))])
    
    admin_text = f"""
╔══════════════════════════════════════╗
║       👑 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑: ADMIN PANEL</b> 👑   ║
╠══════════════════════════════════════╣
║
║  <b>📊 𝐒𝐭𝐚𝐭𝐢𝐬𝐭𝐢𝐜𝐬:</b>
║  • 𝐓𝐨𝐭𝐚𝐥 𝐔𝐬𝐞𝐫𝐬: {total_users}
║  • 𝐀𝐜𝐭𝐢𝐯𝐞 𝐒𝐮𝐛𝐬: {active_subs}
║  • 𝐑𝐮𝐧𝐧𝐢𝐧𝐠 𝐁𝐨𝐭𝐬: {running_bots}
║  • 𝐀𝐝𝐦𝐢𝐧𝐬: {len(admin_ids)}
║  • 𝐑𝐞𝐪𝐮𝐢𝐫𝐞𝐝 𝐂𝐡𝐚𝐧𝐧𝐞𝐥𝐬: {len(REQUIRED_CHANNELS)}
║
║  <b>🔧 𝐂𝐨𝐦𝐦𝐚𝐧𝐝𝐬:</b>
║  • /broadcast - 𝐒𝐞𝐧𝐝 𝐭𝐨 𝐚𝐥𝐥
║  • /subscribe - 𝐀𝐝𝐝 𝐬𝐮𝐛𝐬𝐜𝐫𝐢𝐩𝐭𝐢𝐨𝐧
║  • /lock - 𝐋𝐨𝐜𝐤/𝐮𝐧𝐥𝐨𝐜𝐤 𝐛𝐨𝐭
║  • /addadmin - 𝐀𝐝𝐝 𝐚𝐝𝐦𝐢𝐧
║  • /removeadmin - 𝐑𝐞𝐦𝐨𝐯𝐞 𝐚𝐝𝐦𝐢𝐧
║  • /stopall - 𝐒𝐭𝐨𝐩 𝐚𝐥𝐥 𝐛𝐨𝐭𝐬
║  • /channels - 𝐌𝐚𝐧𝐚𝐠𝐞 𝐜𝐡𝐚𝐧𝐧𝐞𝐥𝐬
║
╚══════════════════════════════════════╝
"""
    bot.send_message(
        message.chat.id, 
        admin_text, 
        parse_mode='HTML', 
        reply_markup=get_admin_panel_keyboard()
    )

# ==================== DOCUMENT UPLOAD HANDLER ====================

def handle_document_upload(message):
    """Handle document uploads"""
    user_id = message.from_user.id
    
    # Check channel membership
    not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
    if not_joined:
        text, markup = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
        if text and markup:
            bot.send_message(message.chat.id, text, parse_mode='HTML', reply_markup=markup)
            return
    
    current_count = get_user_file_count(user_id)
    limit = get_user_file_limit(user_id)
    
    if current_count >= limit:
        bot.reply_to(
            message, 
            f"❌ 𝐅𝐢𝐥𝐞 𝐥𝐢𝐦𝐢𝐭 𝐫𝐞𝐚𝐜𝐡𝐞𝐝! ({current_count}/{int(limit) if limit != float('inf') else '∞'})"
        )
        return
    
    file_name = message.document.file_name
    file_size = message.document.file_size
    file_ext = file_name.split('.')[-1].lower() if '.' in file_name else ''
    
    # Check if allowed extension
    if not is_allowed_file(file_name):
        bot.reply_to(message, f"❌ 𝐔𝐧𝐬𝐮𝐩𝐩𝐨𝐫𝐭𝐞𝐝 𝐟𝐢𝐥𝐞 𝐭𝐲𝐩𝐞: .{file_ext}")
        return
    
    # Check file size
    is_valid, error_msg = validate_file_size(file_size)
    if not is_valid:
        bot.reply_to(message, error_msg)
        return
    
    upload_text = f"""
╔══════════════════════════════════════╗
║      📤 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑: UPLOADING</b> 📤     ║
╠══════════════════════════════════════╣
║
║  📄 𝐅𝐢𝐥𝐞: <code>{file_name[:25]}</code>
║  📦 𝐒𝐢𝐳𝐞: {format_size(file_size)}
║
"""
    progress_msg = bot.reply_to(
        message, 
        upload_text + "║  ⏳ 𝐃𝐨𝐰𝐧𝐥𝐨𝐚𝐝𝐢𝐧𝐠...\n╚══════════════════════════════════════╝", 
        parse_mode='HTML'
    )
    
    try:
        # Download file
        file_info = bot.get_file(message.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        bot.edit_message_text(
            upload_text + "║  📥 𝐏𝐫𝐨𝐜𝐞𝐬𝐬𝐢𝐧𝐠...\n╚══════════════════════════════════════╝",
            message.chat.id, 
            progress_msg.message_id, 
            parse_mode='HTML'
        )
        
        user_folder = get_user_folder(user_id)
        file_path = os.path.join(user_folder, file_name)
        
        if file_ext == 'zip':
            # Handle ZIP file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as tmp:
                tmp.write(downloaded_file)
                tmp_path = tmp.name
            
            try:
                with zipfile.ZipFile(tmp_path, 'r') as zip_ref:
                    zip_ref.extractall(user_folder)
                    
                    # Count extracted files
                    extracted_files = []
                    for root, dirs, files in os.walk(user_folder):
                        for f in files:
                            if f.endswith(('.py', '.js')):
                                extracted_files.append(f)
                                save_user_file(user_id, f, f.split('.')[-1], 0)
                    
                    success_text = upload_text + f"""║  ✅ 𝐙𝐈𝐏 𝐄𝐱𝐭𝐫𝐚𝐜𝐭𝐞𝐝!
║  📁 𝐅𝐢𝐥𝐞𝐬: {len(extracted_files)}
╚══════════════════════════════════════╝
"""
                
                os.unlink(tmp_path)
                
            except zipfile.BadZipFile:
                bot.edit_message_text(
                    upload_text + "║  ❌ 𝐈𝐧𝐯𝐚𝐥𝐢𝐝 𝐙𝐈𝐏!\n╚══════════════════════════════════════╝",
                    message.chat.id, 
                    progress_msg.message_id, 
                    parse_mode='HTML'
                )
                return
        
        else:
            # Handle regular file
            with open(file_path, 'wb') as f:
                f.write(downloaded_file)
            
            save_user_file(user_id, file_name, file_ext, file_size)
            
            success_text = upload_text + f"""║  ✅ 𝐔𝐩𝐥𝐨𝐚𝐝 𝐂𝐨𝐦𝐩𝐥𝐞𝐭𝐞!
╚══════════════════════════════════════╝
"""
        
        # Show success message with actions
        try:
            bot.edit_message_text(
                success_text, 
                message.chat.id, 
                progress_msg.message_id,
                parse_mode='HTML', 
                reply_markup=get_upload_success_keyboard(file_name, file_ext)
            )
        except:
            bot.send_message(
                message.chat.id, 
                success_text, 
                parse_mode='HTML', 
                reply_markup=get_upload_success_keyboard(file_name, file_ext)
            )
            
    except Exception as e:
        logger.error(f"Upload error: {e}", exc_info=True)
        try:
            bot.edit_message_text(
                upload_text + f"║  ❌ 𝐄𝐫𝐫𝐨𝐫: {str(e)[:30]}\n╚══════════════════════════════════════╝",
                message.chat.id, 
                progress_msg.message_id, 
                parse_mode='HTML'
            )
        except:
            bot.reply_to(message, f"❌ 𝐔𝐩𝐥𝐨𝐚𝐝 𝐟𝐚𝐢𝐥𝐞𝐝: {str(e)[:100]}")

# ==================== HELPER FUNCTIONS ====================

def get_user_file_limit(user_id):
    """Get file upload limit for user"""
    if user_id == OWNER_ID:
        return OWNER_LIMIT
    if user_id in admin_ids:
        return ADMIN_LIMIT
    
    subscription = get_subscription(user_id)
    if subscription and subscription.get('is_active'):
        return SUBSCRIBED_USER_LIMIT
    
    return FREE_USER_LIMIT

def cleanup_script(script_key):
    """Clean up script resources"""
    if script_key in bot_scripts:
        script_info = bot_scripts[script_key]
        
        # Close log file if open
        if 'log_file' in script_info and hasattr(script_info['log_file'], 'close'):
            try:
                if not script_info['log_file'].closed:
                    script_info['log_file'].close()
            except:
                pass
        
        # Remove from database
        remove_running_script(script_key)
        
        # Remove from memory
        del bot_scripts[script_key]
        
        logger.info(f"Cleaned up script: {script_key}")
        return True
    return False

def kill_process_tree(process_info):
    """Kill a process and all its children"""
    script_key = process_info.get('script_key', 'N/A')
    pid = None
    
    try:
        # Close log file
        if 'log_file' in process_info and hasattr(process_info['log_file'], 'close'):
            try:
                if not process_info['log_file'].closed:
                    process_info['log_file'].close()
            except:
                pass
        
        process = process_info.get('process')
        if process and hasattr(process, 'pid'):
            pid = process.pid
            try:
                parent = psutil.Process(pid)
                children = parent.children(recursive=True)
                
                # Kill children first
                for child in children:
                    try:
                        child.terminate()
                    except psutil.NoSuchProcess:
                        pass
                
                # Wait for children to die
                gone, alive = psutil.wait_procs(children, timeout=2)
                
                # Force kill any remaining children
                for p in alive:
                    try:
                        p.kill()
                    except:
                        pass
                
                # Kill parent
                try:
                    parent.terminate()
                    parent.wait(timeout=2)
                except psutil.TimeoutExpired:
                    parent.kill()
                except psutil.NoSuchProcess:
                    pass
                    
            except psutil.NoSuchProcess:
                logger.warning(f"Process {pid} already gone")
            except Exception as e:
                logger.error(f"Error killing process: {e}")
    
    except Exception as e:
        logger.error(f"Error in kill_process_tree: {e}")
    
    finally:
        cleanup_script(script_key)

print("✅ handlers.py loaded successfully!")