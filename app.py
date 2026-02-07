# -*- coding: utf-8 -*-
# 📄 app.py - Main entry point for EXU CODER Bot

import os
import sys
import time
import logging
import atexit
import signal
from datetime import datetime
from threading import Thread

import telebot
from flask import Flask

# Import our modules
from config import *
from utils import *
from keyboard import *
from database import *
from handlers import *

# ==================== GLOBAL VARIABLES ====================

# Bot instance
bot = telebot.TeleBot(TOKEN, parse_mode='HTML')

# Global data structures (shared across modules)
bot_scripts = {}
user_subscriptions = {}
user_files = {}
admin_ids = {OWNER_ID, ADMIN_ID}
active_users = set()
bot_locked = False
bot_start_time = datetime.now()

# Set bot instance in handlers module
import handlers
handlers.bot = bot

# ==================== FLASK KEEP ALIVE ====================

# Flask app for keep-alive (for hosting platforms)
app = Flask('')

@app.route('/')
def home():
    return "🤖 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 🦁 is Running!"

@app.route('/health')
def health():
    return {
        "status": "healthy", 
        "uptime": get_uptime(bot_start_time),
        "users": len(active_users),
        "scripts": len(bot_scripts)
    }

@app.route('/stats')
def stats():
    """Simple stats endpoint"""
    from utils import get_system_stats
    stats = get_system_stats()
    return {
        "status": "running",
        "uptime": get_uptime(bot_start_time),
        "cpu": stats['cpu'],
        "memory": stats['memory_used'],
        "disk": stats['disk_used'],
        "active_users": len(active_users),
        "running_scripts": len([k for k, v in bot_scripts.items() if is_process_running(v.get('process'))])
    }

def run_flask():
    """Run Flask server for keep-alive"""
    try:
        print(f"🌐 Starting Flask server on {HOST}:{PORT}")
        app.run(host=HOST, port=PORT, debug=False, threaded=True)
    except Exception as e:
        print(f"❌ Flask server error: {e}")

def keep_alive():
    """Start keep-alive server in background thread"""
    try:
        t = Thread(target=run_flask, daemon=True)
        t.start()
        print("✅ Flask Keep-Alive server started.")
        return True
    except Exception as e:
        print(f"❌ Failed to start keep-alive: {e}")
        return False

# ==================== SETUP HANDLERS ====================

def setup_handlers():
    """Setup all bot handlers"""
    
    # Command handlers
    @bot.message_handler(commands=['start', 'help', 'stats', 'statistics', 
                                   'speed', 'running', 'channels'])
    def command_dispatcher(message):
        command = message.text.split()[0].lower()
        
        if command == '/start':
            handle_start_command(message)
        elif command == '/help':
            handle_help_command(message)
        elif command in ['/stats', '/statistics']:
            handle_stats_command(message)
        elif command == '/speed':
            handle_speed_command(message)
        elif command == '/running':
            handle_running_command(message)
        elif command == '/channels':
            handle_channels_command(message)
    
    # Admin commands
    @bot.message_handler(commands=['broadcast', 'lock', 'unlock', 'addadmin', 
                                   'removeadmin', 'stopall', 'addchannel', 
                                   'removechannel', 'subscribe'])
    def admin_command_dispatcher(message):
        user_id = message.from_user.id
        if user_id != OWNER_ID and user_id not in admin_ids:
            bot.reply_to(message, "❌ 𝐀𝐝𝐦𝐢𝐧 𝐨𝐧𝐥𝐲!")
            return
        
        command = message.text.split()[0].lower()
        
        if command == '/broadcast':
            handle_broadcast_request(message)
        elif command in ['/lock', '/unlock']:
            handle_lock_bot(message)
        elif command == '/addadmin':
            # Handle add admin
            parts = message.text.split()
            if len(parts) < 2:
                bot.reply_to(message, "Usage: /addadmin <user_id>")
                return
            try:
                new_admin_id = int(parts[1])
                if add_admin(new_admin_id, user_id):
                    bot.reply_to(message, f"✅ Admin {new_admin_id} added successfully!")
                else:
                    bot.reply_to(message, "❌ Failed to add admin.")
            except ValueError:
                bot.reply_to(message, "❌ Invalid user ID.")
        elif command == '/removeadmin':
            # Handle remove admin
            parts = message.text.split()
            if len(parts) < 2:
                bot.reply_to(message, "Usage: /removeadmin <user_id>")
                return
            try:
                remove_admin_id = int(parts[1])
                if remove_admin(remove_admin_id, user_id):
                    bot.reply_to(message, f"✅ Admin {remove_admin_id} removed successfully!")
                else:
                    bot.reply_to(message, "❌ Failed to remove admin.")
            except ValueError:
                bot.reply_to(message, "❌ Invalid user ID.")
        elif command == '/stopall':
            # Stop all running bots
            count = 0
            for script_key in list(bot_scripts.keys()):
                script_info = bot_scripts[script_key]
                if is_process_running(script_info.get('process')):
                    kill_process_tree(script_info)
                    count += 1
            bot.reply_to(message, f"✅ Stopped {count} running bots.")
        elif command == '/addchannel':
            # Add required channel
            parts = message.text.split()
            if len(parts) < 2:
                bot.reply_to(message, "Usage: /addchannel @channel_username")
                return
            channel = parts[1].strip()
            if not channel.startswith('@'):
                channel = '@' + channel
            if save_required_channel(channel, user_id):
                REQUIRED_CHANNELS.append(channel)
                bot.reply_to(message, f"✅ Channel {channel} added successfully!")
            else:
                bot.reply_to(message, "❌ Failed to add channel.")
        elif command == '/removechannel':
            # Remove required channel
            parts = message.text.split()
            if len(parts) < 2:
                bot.reply_to(message, "Usage: /removechannel @channel_username")
                return
            channel = parts[1].strip()
            if not channel.startswith('@'):
                channel = '@' + channel
            if remove_required_channel(channel):
                if channel in REQUIRED_CHANNELS:
                    REQUIRED_CHANNELS.remove(channel)
                bot.reply_to(message, f"✅ Channel {channel} removed successfully!")
            else:
                bot.reply_to(message, "❌ Failed to remove channel.")
        elif command == '/subscribe':
            # Add subscription
            parts = message.text.split()
            if len(parts) < 3:
                bot.reply_to(message, "Usage: /subscribe <user_id> <days>")
                return
            try:
                target_user = int(parts[1])
                days = int(parts[2])
                expiry = datetime.now() + timedelta(days=days)
                if save_subscription(target_user, expiry, "manual"):
                    bot.reply_to(message, f"✅ Subscription added for user {target_user} for {days} days.")
                else:
                    bot.reply_to(message, "❌ Failed to add subscription.")
            except ValueError:
                bot.reply_to(message, "❌ Invalid user ID or days.")
    
    # Text message handler (for button presses)
    @bot.message_handler(content_types=['text'])
    def text_message_handler(message):
        handle_text_message(message)
    
    # Document upload handler
    @bot.message_handler(content_types=['document'])
    def document_handler(message):
        handle_document_upload(message)
    
    # Callback query handler
    @bot.callback_query_handler(func=lambda call: True)
    def callback_handler(call):
        handle_callback_query(call)
    
    print("✅ All handlers setup completed.")

# ==================== CALLBACK HANDLER ====================

def handle_callback_query(call):
    """Handle all callback queries"""
    user_id = call.from_user.id
    data = call.data
    
    try:
        # Route callbacks based on data
        if data == "verify_channels":
            handle_verify_channels_callback(call)
        elif data.startswith("file_"):
            handle_file_callback(call)
        elif data.startswith("run_"):
            handle_run_callback(call)
        elif data.startswith("stop_"):
            handle_stop_callback(call)
        elif data.startswith("delete_"):
            handle_delete_callback(call)
        elif data.startswith("download_"):
            handle_download_callback(call)
        elif data.startswith("logs_"):
            handle_logs_callback(call)
        elif data.startswith("restart_"):
            handle_restart_callback(call)
        elif data.startswith("confirm_delete_"):
            handle_confirm_delete_callback(call)
        elif data.startswith("cancel_delete_"):
            bot.answer_callback_query(call.id, "❌ Cancelled")
            show_user_files_callback(call)
        elif data == "back_to_files":
            show_user_files_callback(call)
        elif data == "back_to_main":
            handle_back_to_main(call)
        elif data == "admin_stopall":
            handle_admin_stopall(call)
        elif data == "admin_channels":
            handle_admin_channels(call)
        elif data == "admin_fullstats":
            handle_admin_fullstats(call)
        elif data == "admin_logs":
            handle_admin_logs(call)
        elif data == "add_required_channel":
            handle_add_required_channel(call)
        elif data == "remove_required_channel":
            handle_remove_required_channel(call)
        elif data == "view_required_channels":
            handle_view_required_channels(call)
        elif data == "back_to_admin":
            handle_back_to_admin(call)
        elif data.startswith("subscribe_"):
            handle_subscribe_callback(call)
        elif data == "upload_more":
            handle_upload_more(call)
        else:
            bot.answer_callback_query(call.id, "❌ Unknown action")
            
    except Exception as e:
        logger.error(f"Callback error: {e}", exc_info=True)
        bot.answer_callback_query(call.id, f"❌ Error: {str(e)[:50]}")

# ==================== CALLBACK FUNCTIONS ====================

def handle_verify_channels_callback(call):
    """Verify channel membership"""
    user_id = call.from_user.id
    not_joined = check_all_channels(bot, user_id, REQUIRED_CHANNELS)
    
    if not not_joined:
        # All channels joined
        success_text = """
╔══════════════════════════════════════╗
║      ✅ <b>VERIFICATION SUCCESS</b> ✅      ║
╠══════════════════════════════════════╣
║                                       ║
║  🎉 All channels verified successfully!║
║  You can now use the bot.             ║
║                                       ║
╚══════════════════════════════════════╝
"""
        try:
            bot.edit_message_text(
                success_text, 
                call.message.chat.id, 
                call.message.message_id, 
                parse_mode='HTML'
            )
        except:
            bot.send_message(call.message.chat.id, success_text, parse_mode='HTML')
        
        # Send welcome message
        welcome_text = f"""
╔══════════════════════════════════════╗
║    🤖 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 🦁</b>                 ║
╠══════════════════════════════════════╣
║
║  👋 𝐖𝐞𝐥𝐜𝐨𝐦𝐞, <b>{call.from_user.first_name}</b>!
║
║  ✅ 𝐂𝐡𝐚𝐧𝐧𝐞𝐥𝐬 𝐯𝐞𝐫𝐢𝐟𝐢𝐞𝐝 𝐬𝐮𝐜𝐜𝐞𝐬𝐬𝐟𝐮𝐥𝐥𝐲!
║  𝐘𝐨𝐮 𝐜𝐚𝐧 𝐧𝐨𝐰 𝐮𝐬𝐞 𝐚𝐥𝐥 𝐟𝐞𝐚𝐭𝐮𝐫𝐞𝐬.
║
╚══════════════════════════════════════╝
"""
        bot.send_message(
            call.message.chat.id, 
            welcome_text, 
            parse_mode='HTML', 
            reply_markup=get_main_keyboard(
                user_id, 
                is_admin=user_id in admin_ids, 
                is_owner=user_id == OWNER_ID
            )
        )
        bot.answer_callback_query(call.id, "✅ Verified! Welcome!")
        
    else:
        # Still not joined all channels
        bot.answer_callback_query(call.id, "❌ Join all channels first!", show_alert=True)
        # Update verification message
        text, markup = create_channel_verification_message(bot, user_id, REQUIRED_CHANNELS)
        if text and markup:
            try:
                bot.edit_message_text(
                    text, 
                    call.message.chat.id, 
                    call.message.message_id, 
                    parse_mode='HTML', 
                    reply_markup=markup
                )
            except:
                pass

def handle_file_callback(call):
    """Handle file selection callback"""
    file_name = call.data[5:]  # Remove "file_" prefix
    
    user_id = call.from_user.id
    file_info = get_file_info(user_id, file_name)
    
    if not file_info:
        bot.answer_callback_query(call.id, "❌ File not found!")
        return
    
    # Check if file is running
    script_key = f"{user_id}_{file_name}"
    is_running = script_key in bot_scripts and is_process_running(bot_scripts[script_key].get('process'))
    
    # Get file info
    file_size = format_size(file_info['file_size']) if file_info['file_size'] > 0 else "Unknown"
    upload_time = file_info['upload_time'][:16].replace('T', ' ')
    
    file_text = f"""
📄 <b>File Details</b>

<b>Name:</b> <code>{file_name}</code>
<b>Type:</b> {file_info['file_type'].upper()}
<b>Size:</b> {file_size}
<b>Uploaded:</b> {upload_time}
<b>Status:</b> {'🟢 Running' if is_running else '🔴 Stopped'}
"""
    
    bot.edit_message_text(
        file_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode='HTML',
        reply_markup=get_file_actions_keyboard(file_name, is_running, file_info['file_type'])
    )
    bot.answer_callback_query(call.id)

def handle_run_callback(call):
    """Handle run script callback"""
    file_name = call.data[4:]  # Remove "run_" prefix
    user_id = call.from_user.id
    
    # Get file info
    file_info = get_file_info(user_id, file_name)
    if not file_info:
        bot.answer_callback_query(call.id, "❌ File not found!")
        return
    
    # Check if already running
    script_key = f"{user_id}_{file_name}"
    if script_key in bot_scripts and is_process_running(bot_scripts[script_key].get('process')):
        bot.answer_callback_query(call.id, "❌ Script is already running!")
        return
    
    # Get user folder
    user_folder = get_user_folder(user_id)
    file_path = os.path.join(user_folder, file_name)
    
    if not os.path.exists(file_path):
        bot.answer_callback_query(call.id, "❌ File not found on server!")
        return
    
    # Run script based on file type
    if file_info['file_type'] == 'py':
        run_python_script(file_path, user_id, user_folder, file_name, call.message)
    elif file_info['file_type'] == 'js':
        run_javascript_script(file_path, user_id, user_folder, file_name, call.message)
    else:
        bot.answer_callback_query(call.id, "❌ Can only run .py or .js files!")
    
    bot.answer_callback_query(call.id, "▶️ Starting script...")

def run_python_script(script_path, user_id, user_folder, file_name, message_obj, attempt=1):
    """Run Python script"""
    max_attempts = 3
    if attempt > max_attempts:
        bot.send_message(message_obj.chat.id, f"❌ Failed to run '{file_name}' after {max_attempts} attempts.")
        return
    
    script_key = f"{user_id}_{file_name}"
    
    try:
        # Check syntax first
        check_result = subprocess.run(
            [sys.executable, '-c', f'import ast; ast.parse(open("{script_path}").read())'],
            capture_output=True, text=True, timeout=10
        )
        
        if check_result.returncode != 0:
            bot.send_message(
                message_obj.chat.id,
                f"⚠️ <b>Syntax Error</b>\n<code>{check_result.stderr[:500]}</code>",
                parse_mode='HTML'
            )
            return
        
        # Run script
        log_file_path = os.path.join(LOGS_DIR, f"{script_key}.log")
        log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        
        process = subprocess.Popen(
            [sys.executable, script_path],
            cwd=user_folder,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        # Save script info
        bot_scripts[script_key] = {
            'process': process,
            'file_name': file_name,
            'user_id': user_id,
            'start_time': datetime.now(),
            'log_file': log_file,
            'log_path': log_file_path,
            'script_key': script_key,
            'script_path': script_path,
            'type': 'python'
        }
        
        # Save to database
        save_running_script(script_key, user_id, file_name, process.pid, "python", log_file_path)
        
        time.sleep(2)
        
        if process.poll() is None:
            success_msg = f"""
╔══════════════════════════════════════╗
║     ✅ <b>SCRIPT RUNNING</b> ✅           ║
╠══════════════════════════════════════╣
║ 📄 <b>File:</b> <code>{file_name[:25]}</code>
║ 🆔 <b>PID:</b> {process.pid}
║ ⏱️ <b>Started:</b> {datetime.now().strftime('%H:%M:%S')}
╚══════════════════════════════════════╝
"""
            bot.send_message(message_obj.chat.id, success_msg, parse_mode='HTML')
            log_action(user_id, "SCRIPT_START", f"Started {file_name} (PID: {process.pid})")
        else:
            # Script failed
            log_file.close()
            with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                error_output = f.read()[-1000:]
            
            # Check for missing modules
            match = re.search(r"ModuleNotFoundError: No module named '(.+?)'", error_output)
            if match and attempt < max_attempts:
                module_name = match.group(1).strip()
                if attempt_install_pip(bot, module_name, message_obj):
                    time.sleep(1)
                    run_python_script(script_path, user_id, user_folder, file_name, message_obj, attempt + 1)
                    return
            
            error_msg = f"""
╔══════════════════════════════════════╗
║     ❌ <b>SCRIPT FAILED</b> ❌             ║
╠══════════════════════════════════════╣
║ 📄 <b>File:</b> <code>{file_name[:25]}</code>
║ ❗ <b>Exit Code:</b> {process.returncode}
╠══════════════════════════════════════╣
<code>{error_output[:400]}</code>
╚══════════════════════════════════════╝
"""
            bot.send_message(message_obj.chat.id, error_msg, parse_mode='HTML')
            cleanup_script(script_key)
    
    except Exception as e:
        logger.error(f"Error running script: {e}", exc_info=True)
        bot.send_message(message_obj.chat.id, f"❌ Error: {str(e)[:200]}")

def run_javascript_script(script_path, user_id, user_folder, file_name, message_obj, attempt=1):
    """Run JavaScript/Node.js script"""
    max_attempts = 3
    if attempt > max_attempts:
        bot.send_message(message_obj.chat.id, f"❌ Failed to run '{file_name}' after {max_attempts} attempts.")
        return
    
    script_key = f"{user_id}_{file_name}"
    
    try:
        log_file_path = os.path.join(LOGS_DIR, f"{script_key}.log")
        log_file = open(log_file_path, 'w', encoding='utf-8', errors='ignore')
        
        process = subprocess.Popen(
            ['node', script_path],
            cwd=user_folder,
            stdout=log_file,
            stderr=subprocess.STDOUT,
            text=True,
            encoding='utf-8',
            errors='ignore'
        )
        
        bot_scripts[script_key] = {
            'process': process,
            'file_name': file_name,
            'user_id': user_id,
            'start_time': datetime.now(),
            'log_file': log_file,
            'log_path': log_file_path,
            'script_key': script_key,
            'script_path': script_path,
            'type': 'js'
        }
        
        save_running_script(script_key, user_id, file_name, process.pid, "javascript", log_file_path)
        
        time.sleep(2)
        
        if process.poll() is None:
            success_msg = f"""
╔══════════════════════════════════════╗
║     ✅ <b>NODE.JS RUNNING</b> ✅         ║
╠══════════════════════════════════════╣
║ 📄 <b>File:</b> <code>{file_name[:25]}</code>
║ 🆔 <b>PID:</b> {process.pid}
║ ⏱️ <b>Started:</b> {datetime.now().strftime('%H:%M:%S')}
╚══════════════════════════════════════╝
"""
            bot.send_message(message_obj.chat.id, success_msg, parse_mode='HTML')
        else:
            log_file.close()
            with open(log_file_path, 'r', encoding='utf-8', errors='ignore') as f:
                error_output = f.read()[-1000:]
            
            match = re.search(r"Cannot find module '(.+?)'", error_output)
            if match and attempt < max_attempts:
                module_name = match.group(1).strip()
                if attempt_install_npm(bot, module_name, user_folder, message_obj):
                    time.sleep(1)
                    run_javascript_script(script_path, user_id, user_folder, file_name, message_obj, attempt + 1)
                    return
            
            error_msg = f"""
╔══════════════════════════════════════╗
║     ❌ <b>NODE.JS FAILED</b> ❌           ║
╠══════════════════════════════════════╣
║ 📄 <b>File:</b> <code>{file_name[:25]}</code>
║ ❗ <b>Exit Code:</b> {process.returncode}
╠══════════════════════════════════════╣
<code>{error_output[:400]}</code>
╚══════════════════════════════════════╝
"""
            bot.send_message(message_obj.chat.id, error_msg, parse_mode='HTML')
            cleanup_script(script_key)
    
    except FileNotFoundError:
        bot.send_message(message_obj.chat.id, "❌ Node.js not found! Install Node.js first.")
    except Exception as e:
        logger.error(f"Error running JS script: {e}", exc_info=True)
        bot.send_message(message_obj.chat.id, f"❌ Error: {str(e)[:200]}")

def handle_stop_callback(call):
    """Handle stop script callback"""
    file_name = call.data[5:]  # Remove "stop_" prefix
    user_id = call.from_user.id
    script_key = f"{user_id}_{file_name}"
    
    if script_key not in bot_scripts:
        bot.answer_callback_query(call.id, "❌ Script not running!")
        return
    
    script_info = bot_scripts[script_key]
    
    # Ask for confirmation
    confirm_text = f"""
⚠️ <b>Stop Script Confirmation</b>

Are you sure you want to stop:
<code>{file_name}</code>

PID: {script_info.get('process', {}).pid if script_info.get('process') else 'N/A'}
"""
    
    bot.edit_message_text(
        confirm_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode='HTML',
        reply_markup=get_file_confirmation_keyboard(file_name, "stop")
    )
    bot.answer_callback_query(call.id)

def handle_delete_callback(call):
    """Handle delete file callback"""
    file_name = call.data[7:]  # Remove "delete_" prefix
    user_id = call.from_user.id
    
    # Check if file exists
    if not get_file_info(user_id, file_name):
        bot.answer_callback_query(call.id, "❌ File not found!")
        return
    
    # Check if running
    script_key = f"{user_id}_{file_name}"
    if script_key in bot_scripts and is_process_running(bot_scripts[script_key].get('process')):
        bot.answer_callback_query(call.id, "❌ Stop the script first before deleting!")
        return
    
    # Ask for confirmation
    confirm_text = f"""
⚠️ <b>Delete File Confirmation</b>

Are you sure you want to delete:
<code>{file_name}</code>

This action cannot be undone!
"""
    
    bot.edit_message_text(
        confirm_text,
        call.message.chat.id,
        call.message.message_id,
        parse_mode='HTML',
        reply_markup=get_file_confirmation_keyboard(file_name, "delete")
    )
    bot.answer_callback_query(call.id)

def handle_confirm_delete_callback(call):
    """Handle confirm delete callback"""
    file_name = call.data[15:]  # Remove "confirm_delete_" prefix
    user_id = call.from_user.id
    
    # Delete file from database
    if remove_user_file(user_id, file_name):
        # Delete physical file
        user_folder = get_user_folder(user_id)
        file_path = os.path.join(user_folder, file_name)
        
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            logger.error(f"Error deleting file {file_path}: {e}")
        
        # Update message
        success_text = f"""
✅ <b>File Deleted</b>

Successfully deleted:
<code>{file_name}</code>
"""
        bot.edit_message_text(
            success_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=get_back_keyboard("files")
        )
        bot.answer_callback_query(call.id, "✅ File deleted!")
    else:
        bot.answer_callback_query(call.id, "❌ Failed to delete file!")

def handle_download_callback(call):
    """Handle download file callback"""
    file_name = call.data[9:]  # Remove "download_" prefix
    user_id = call.from_user.id
    
    user_folder = get_user_folder(user_id)
    file_path = os.path.join(user_folder, file_name)
    
    if not os.path.exists(file_path):
        bot.answer_callback_query(call.id, "❌ File not found!")
        return
    
    try:
        with open(file_path, 'rb') as file:
            bot.send_document(call.message.chat.id, file, caption=f"📥 {file_name}")
        bot.answer_callback_query(call.id, "📥 File sent!")
    except Exception as e:
        logger.error(f"Error sending file: {e}")
        bot.answer_callback_query(call.id, "❌ Error sending file!")

def handle_logs_callback(call):
    """Handle view logs callback"""
    file_name = call.data[5:]  # Remove "logs_" prefix
    user_id = call.from_user.id
    script_key = f"{user_id}_{file_name}"
    
    if script_key not in bot_scripts:
        bot.answer_callback_query(call.id, "❌ Script not running!")
        return
    
    log_path = bot_scripts[script_key].get('log_path')
    if not log_path or not os.path.exists(log_path):
        bot.answer_callback_query(call.id, "❌ Log file not found!")
        return
    
    try:
        with open(log_path, 'r', encoding='utf-8', errors='ignore') as f:
            logs = f.read()[-2000:]  # Last 2000 characters
        
        if not logs.strip():
            logs = "No logs available yet."
        
        log_text = f"""
📋 <b>Logs for {file_name}</b>

<code>{logs[-1000:]}</code>
"""
        
        bot.send_message(
            call.message.chat.id,
            log_text,
            parse_mode='HTML'
        )
        bot.answer_callback_query(call.id, "📋 Logs sent!")
    except Exception as e:
        logger.error(f"Error reading logs: {e}")
        bot.answer_callback_query(call.id, "❌ Error reading logs!")

def handle_restart_callback(call):
    """Handle restart script callback"""
    file_name = call.data[8:]  # Remove "restart_" prefix
    user_id = call.from_user.id
    script_key = f"{user_id}_{file_name}"
    
    # Stop if running
    if script_key in bot_scripts:
        script_info = bot_scripts[script_key]
        kill_process_tree(script_info)
    
    # Get file info and run again
    file_info = get_file_info(user_id, file_name)
    if not file_info:
        bot.answer_callback_query(call.id, "❌ File not found!")
        return
    
    user_folder = get_user_folder(user_id)
    file_path = os.path.join(user_folder, file_name)
    
    if file_info['file_type'] == 'py':
        run_python_script(file_path, user_id, user_folder, file_name, call.message)
    elif file_info['file_type'] == 'js':
        run_javascript_script(file_path, user_id, user_folder, file_name, call.message)
    
    bot.answer_callback_query(call.id, "🔄 Restarting...")

def show_user_files_callback(call):
    """Show user files via callback"""
    user_id = call.from_user.id
    
    # This would be similar to show_user_files() but for callback
    # Simplified version
    files = get_user_files(user_id)
    
    if not files:
        text = "📂 <b>Your Files</b>\n\nNo files found."
    else:
        text = f"📂 <b>Your Files ({len(files)} total)</b>\n\n"
        for i, file_info in enumerate(files[:5], 1):
            text += f"{i}. <code>{file_info['file_name']}</code>\n"
    
    markup = types.InlineKeyboardMarkup()
    if files:
        markup.add(types.InlineKeyboardButton(
            f"📄 {files[0]['file_name'][:15]}",
            callback_data=f"file_{files[0]['file_name']}"
        ))
    markup.add(types.InlineKeyboardButton("📤 Upload More", callback_data="upload_more"))
    
    try:
        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            parse_mode='HTML',
            reply_markup=markup
        )
    
    bot.answer_callback_query(call.id)

def handle_back_to_main(call):
    """Handle back to main menu"""
    user_id = call.from_user.id
    
    try:
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except:
        pass
    
    welcome_text = f"""
╔══════════════════════════════════════╗
║    🤖 <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 🦁</b>                 ║
╠══════════════════════════════════════╣
║
║  👋 Welcome back, <b>{call.from_user.first_name}</b>!
║
╚══════════════════════════════════════╝
"""
    
    bot.send_message(
        call.message.chat.id,
        welcome_text,
        parse_mode='HTML',
        reply_markup=get_main_keyboard(
            user_id,
            is_admin=user_id in admin_ids,
            is_owner=user_id == OWNER_ID
        )
    )
    bot.answer_callback_query(call.id)

# ==================== ADMIN CALLBACKS ====================

def handle_admin_stopall(call):
    """Handle admin stop all bots"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    count = 0
    for script_key in list(bot_scripts.keys()):
        script_info = bot_scripts[script_key]
        if is_process_running(script_info.get('process')):
            kill_process_tree(script_info)
            count += 1
    
    bot.answer_callback_query(call.id, f"✅ Stopped {count} bots!")
    
    # Update message
    try:
        bot.edit_message_text(
            f"✅ Stopped {count} running bots.",
            call.message.chat.id,
            call.message.message_id
        )
    except:
        pass

def handle_admin_channels(call):
    """Handle admin channel management"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    channels_text = f"""
╔══════════════════════════════════════╗
║   📢 <b>CHANNEL MANAGEMENT</b> 📢        ║
╠══════════════════════════════════════╣
║
║  <b>Current Required Channels:</b>
"""
    
    if REQUIRED_CHANNELS:
        for i, channel in enumerate(REQUIRED_CHANNELS, 1):
            channels_text += f"║  {i}. {channel}\n"
    else:
        channels_text += "║  No channels set\n"
    
    channels_text += """║
╠══════════════════════════════════════╣
║  <b>Manage Channels:</b>
║
╚══════════════════════════════════════╝
"""
    
    try:
        bot.edit_message_text(
            channels_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=get_channel_management_keyboard()
        )
    except:
        bot.send_message(
            call.message.chat.id,
            channels_text,
            parse_mode='HTML',
            reply_markup=get_channel_management_keyboard()
        )
    
    bot.answer_callback_query(call.id)

def handle_admin_fullstats(call):
    """Handle admin full statistics"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    # This would show more detailed stats
    # For now, just show system stats
    stats_text = create_system_stats_message()
    
    try:
        bot.edit_message_text(
            stats_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML'
        )
    except:
        bot.send_message(
            call.message.chat.id,
            stats_text,
            parse_mode='HTML'
        )
    
    bot.answer_callback_query(call.id)

def handle_admin_logs(call):
    """Handle admin view logs"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    logs = get_recent_logs(10)
    
    if not logs:
        log_text = "📋 <b>Recent Logs</b>\n\nNo logs available."
    else:
        log_text = "📋 <b>Recent Logs</b>\n\n"
        for log in logs:
            log_text += f"[{log['timestamp'][11:19]}] {log['action']}: {log['details'][:50]}\n"
    
    try:
        bot.edit_message_text(
            log_text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML'
        )
    except:
        bot.send_message(
            call.message.chat.id,
            log_text,
            parse_mode='HTML'
        )
    
    bot.answer_callback_query(call.id)

def handle_add_required_channel(call):
    """Handle add required channel"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    bot.send_message(
        call.message.chat.id,
        "📢 Send the channel username (e.g. @channelname):"
    )
    # Would need to register next step handler
    bot.answer_callback_query(call.id, "Enter channel username...")

def handle_remove_required_channel(call):
    """Handle remove required channel"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    if not REQUIRED_CHANNELS:
        bot.answer_callback_query(call.id, "❌ No channels to remove!")
        return
    
    text = "➖ <b>Remove Required Channel</b>\n\nSelect a channel to remove:"
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = []
    
    for channel in REQUIRED_CHANNELS:
        buttons.append(types.InlineKeyboardButton(
            f"❌ {channel}",
            callback_data=f"remove_channel_{channel}"
        ))
    
    for i in range(0, len(buttons), 2):
        if i+1 < len(buttons):
            markup.row(buttons[i], buttons[i+1])
        else:
            markup.row(buttons[i])
    
    markup.row(types.InlineKeyboardButton("🔙 Back", callback_data="admin_channels"))
    
    try:
        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            parse_mode='HTML',
            reply_markup=markup
        )
    
    bot.answer_callback_query(call.id)

def handle_view_required_channels(call):
    """Handle view required channels"""
    text = f"📋 <b>Required Channels List</b>\n\nTotal: {len(REQUIRED_CHANNELS)} channels\n\n"
    
    if REQUIRED_CHANNELS:
        for i, channel in enumerate(REQUIRED_CHANNELS, 1):
            text += f"{i}. {channel}\n"
    else:
        text += "No required channels set\n"
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🔙 Back", callback_data="admin_channels"))
    
    try:
        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode='HTML',
            reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            text,
            parse_mode='HTML',
            reply_markup=markup
        )
    
    bot.answer_callback_query(call.id)

def handle_back_to_admin(call):
    """Handle back to admin panel"""
    user_id = call.from_user.id
    if user_id != OWNER_ID and user_id not in admin_ids:
        bot.answer_callback_query(call.id, "❌ Admin only!")
        return
    
    # Call the admin panel function from handlers
    class FakeMessage:
        def __init__(self, call):
            self.chat = call.message.chat
            self.from_user = call.from_user
    
    show_admin_panel(FakeMessage(call))
    bot.answer_callback_query(call.id)

def handle_subscribe_callback(call):
    """Handle subscription callback"""
    plan = call.data[10:]  # Remove "subscribe_" prefix
    
    bot.answer_callback_query(
        call.id,
        f"Contact {YOUR_USERNAME} for {plan} subscription.",
        show_alert=True
    )

def handle_upload_more(call):
    """Handle upload more callback"""
    user_id = call.from_user.id
    
    bot.answer_callback_query(call.id, "📤 Upload a file...")
    
    # Send upload prompt
    current_count = get_user_file_count(user_id)
    limit = get_user_file_limit(user_id)
    
    bot.send_message(
        call.message.chat.id,
        f"""
📤 <b>Upload File</b>
        
Send me a file (.py, .js, .zip, .json, .txt)
        
Current files: {current_count}/{int(limit) if limit != float('inf') else '∞'}
        
Max file size: 10MB
        """,
        parse_mode='HTML'
    )

# ==================== CLEANUP FUNCTIONS ====================

def cleanup_on_exit():
    """Cleanup running processes on exit"""
    logger.info("🧹 Cleaning up EXU CODER...")
    
    # Stop all running scripts
    for script_key in list(bot_scripts.keys()):
        try:
            script_info = bot_scripts[script_key]
            kill_process_tree(script_info)
        except Exception as e:
            logger.error(f"Error cleaning up {script_key}: {e}")
    
    # Cleanup old data
    try:
        cleanup_old_data(30)
    except Exception as e:
        logger.error(f"Error cleaning up old data: {e}")
    
    logger.info("✅ Cleanup complete.")

def signal_handler(signum, frame):
    """Handle system signals"""
    logger.info(f"Received signal {signum}. Shutting down...")
    cleanup_on_exit()
    sys.exit(0)

# ==================== MAIN FUNCTION ====================

def main():
    """Main function to run the bot"""
    print("=" * 60)
    print("🤖 Starting EXU CODER 🦁 Bot...")
    print(f"📁 Base Directory: {BASE_DIR}")
    print(f"💾 Database: {DATABASE_PATH}")
    print(f"📢 Required Channels: {len(REQUIRED_CHANNELS)}")
    print(f"👑 Owner ID: {OWNER_ID}")
    print("=" * 60)
    
    # Setup logging
    logger = setup_logging()
    
    # Ensure directories exist
    ensure_directories()
    
    # Initialize database
    if not init_db():
        print("❌ Failed to initialize database!")
        return
    
    # Load data into memory
    if not load_data_into_memory():
        print("⚠️ Warning: Failed to load data into memory")
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Register cleanup on exit
    atexit.register(cleanup_on_exit)
    
    # Start keep-alive server
    if not keep_alive():
        print("⚠️ Warning: Failed to start keep-alive server")
    
    # Setup bot handlers
    setup_handlers()
    
    # Start bot polling
    print("🚀 Starting bot polling...")
    
    while True:
        try:
            bot.infinity_polling(
                timeout=POLLING_TIMEOUT,
                long_polling_timeout=LONG_POLLING_TIMEOUT,
                logger_level=logging.WARNING
            )
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped by user.")
            break
        except Exception as e:
            logger.error(f"Bot polling error: {e}")
            print(f"❌ Bot error: {e}")
            print("🔄 Restarting in 10 seconds...")
            time.sleep(10)

if __name__ == "__main__":
    main()