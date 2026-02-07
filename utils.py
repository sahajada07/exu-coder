# -*- coding: utf-8 -*-
# 📄 utils.py - All utility, animation and helper functions

import os
import time
import psutil
import logging
import subprocess
import sys
import re
from datetime import datetime
from PIL import Image
import io

from config import (
    EMOJIS, BASE_DIR, LOGS_DIR, IMAGES_DIR,
    ANIMATION_DURATION, ANIMATION_STEPS
)

# Initialize logger
logger = logging.getLogger(__name__)

# ==================== ANIMATION CLASSES ====================

class ProgressAnimation:
    """Handles progress bar animations"""
    
    @staticmethod
    def create_progress_bar(current, total, length=4, style='blocks'):
        """Create a progress bar string using 🟩 and ⬜"""
        progress = int((current / total) * length)
        bar = "🟩" * progress + "⬜" * (length - progress)
        return f"[{bar}]"
    
    @staticmethod
    def create_percentage_bar(percentage, length=20):
        """Create percentage bar for stats"""
        filled = int((percentage / 100) * length)
        bar = '█' * filled + '░' * (length - filled)
        return f"[{bar}] {percentage:.1f}%"

class TerminalAnimation:
    """Creates terminal-style animations and outputs"""
    
    @staticmethod
    def create_terminal_box(title, content, status="running"):
        """Create a terminal-style box"""
        status_icons = {
            "running": "🟢",
            "stopped": "🔴",
            "error": "⚠️",
            "success": "✅",
            "loading": "⏳"
        }
        icon = status_icons.get(status, "📦")
        box = f"""
╔═══════════════════════════════════╗
║ {icon} {title[:30]:<30} ║
╠═══════════════════════════════════╣
║ {content[:32]:<32} ║
╚═══════════════════════════════════╝
"""
        return box

    @staticmethod
    def create_log_entry(action, details, timestamp=None):
        """Create a log-style entry"""
        if timestamp is None:
            timestamp = datetime.now().strftime("%H:%M:%S")
        return f"[{timestamp}] {action}: {details}"

    @staticmethod
    def create_ascii_header(text):
        """Create a simple ASCII header"""
        border = "═" * (len(text) + 4)
        return f"╔{border}╗\n║  {text}  ║\n╚{border}╝"

# ==================== ANIMATED MESSAGE FUNCTIONS ====================

def send_animated_message(bot, chat_id, final_text, animation_type="loading", duration=None, steps=None):
    """
    Send animated message using ⚙️ 𝐋ᴏᴀᴅɪɴɢ... style
    """
    if duration is None:
        duration = ANIMATION_DURATION
    if steps is None:
        steps = ANIMATION_STEPS
    
    try:
        # Map animation types to action texts
        action_map = {
            "loading": "Authenticating session",
            "upload": "Uploading file",
            "download": "Downloading file",
            "delete": "Deleting file",
            "run": "Starting script",
            "stop": "Stopping script",
            "install": "Installing dependencies",
            "terminal": "Initializing terminal",
            "verification": "Verifying channels",
            "processing": "Processing request"
        }
        action_text = action_map.get(animation_type, "Processing")

        msg = None
        for i in range(steps + 1):
            percent = int((i / steps) * 100)
            bar = "🟩" * i + "⬜" * (steps - i)
            display = f"{EMOJIS['loading']} 𝐋ᴏᴀᴅɪɴɢ... ({percent}%)\n[{bar}] {action_text}..."
            
            if i == 0:
                msg = bot.send_message(chat_id, display)
            else:
                try:
                    bot.edit_message_text(display, chat_id, msg.message_id)
                except:
                    pass
            
            time.sleep(duration / steps)

        # Final message
        try:
            bot.edit_message_text(final_text, chat_id, msg.message_id, parse_mode='HTML')
        except:
            bot.send_message(chat_id, final_text, parse_mode='HTML')
        
        return msg
    except Exception as e:
        logger.error(f"Animation error: {e}")
        return bot.send_message(chat_id, final_text, parse_mode='HTML')

def send_progress_animation(bot, chat_id, action_text, total_steps=4, callback=None):
    """Send progress using ⚙️ 𝐋ᴏᴀᴅɪɴɢ... style"""
    try:
        msg = None
        for step in range(total_steps + 1):
            percent = int((step / total_steps) * 100)
            bar = "🟩" * step + "⬜" * (total_steps - step)
            display = f"{EMOJIS['loading']} 𝐋ᴏᴀᴅɪɴɢ... ({percent}%)\n[{bar}] {action_text}..."
            
            if step == 0:
                msg = bot.send_message(chat_id, display)
            else:
                try:
                    bot.edit_message_text(display, chat_id, msg.message_id)
                except:
                    pass
            
            time.sleep(0.4)
            if callback:
                callback(step, total_steps)
        
        return msg
    except Exception as e:
        logger.error(f"Progress animation error: {e}")
        return None

def send_spinner_animation(bot, chat_id, text, duration=3):
    """Fallback spinner animation"""
    return send_animated_message(bot, chat_id, text, "loading", duration)

def send_terminal_animation(bot, chat_id, commands, final_output):
    """Terminal animation wrapper"""
    return send_animated_message(bot, chat_id, final_output, "terminal", 2)

# ==================== SYSTEM UTILITY FUNCTIONS ====================

def get_uptime(start_time=None):
    """Get bot uptime as string"""
    if start_time is None:
        from app import bot_start_time
        start_time = bot_start_time
    
    uptime = datetime.now() - start_time
    days = uptime.days
    hours, remainder = divmod(uptime.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    elif hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    else:
        return f"{minutes}m {seconds}s"

def format_size(size_bytes):
    """Format bytes to human readable size"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ['B', 'KB', 'MB', 'GB', 'TB']
    i = 0
    
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024
        i += 1
    
    return f"{size_bytes:.2f} {size_names[i]}"

def get_system_stats():
    """Get system statistics"""
    try:
        cpu = psutil.cpu_percent(interval=1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage('/')
        
        return {
            'cpu': cpu,
            'memory_used': memory.percent,
            'memory_total': format_size(memory.total),
            'memory_available': format_size(memory.available),
            'disk_used': disk.percent,
            'disk_total': format_size(disk.total),
            'disk_free': format_size(disk.free),
            'boot_time': datetime.fromtimestamp(psutil.boot_time()).strftime('%Y-%m-%d %H:%M:%S')
        }
    except Exception as e:
        logger.error(f"Error getting system stats: {e}")
        return {
            'cpu': 0,
            'memory_used': 0,
            'memory_total': 'N/A',
            'disk_used': 0,
            'disk_total': 'N/A',
            'error': str(e)
        }

def create_system_stats_message():
    """Create formatted system stats message"""
    try:
        stats = get_system_stats()
        
        from app import bot_start_time
        uptime_str = get_uptime(bot_start_time)
        
        # Count running bots
        from app import bot_scripts
        running_bots = 0
        if 'bot_scripts' in globals() or 'bot_scripts' in locals():
            running_bots = len([k for k, v in bot_scripts.items() 
                              if v.get('process') and is_process_running(v['process'])])
        
        # Count active users from database if available
        active_users_count = 0
        try:
            from database import count_active_users
            active_users_count = count_active_users()
        except:
            pass
        
        # Create progress bars
        cpu_bar = ProgressAnimation.create_percentage_bar(stats['cpu'])
        memory_bar = ProgressAnimation.create_percentage_bar(stats['memory_used'])
        disk_bar = ProgressAnimation.create_percentage_bar(stats['disk_used'])
        
        msg = f"""
╔══════════════════════════════════════╗
║       {EMOJIS['stats']} <b>𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 𝐒𝐓𝐀𝐓𝐒</b> {EMOJIS['stats']}         ║
╠══════════════════════════════════════╣
║                                       ║
║  {EMOJIS['cpu']} <b>𝐂𝐏𝐔 𝐔𝐬𝐚𝐠𝐞:</b> {cpu_bar}
║                                       ║
║  {EMOJIS['memory']} <b>𝐌𝐞𝐦𝐨𝐫𝐲:</b> {memory_bar}
║        {stats['memory_used']:.1f}% of {stats['memory_total']}
║                                       ║
║  {EMOJIS['disk']} <b>𝐃𝐢𝐬𝐤:</b> {disk_bar}
║        {stats['disk_used']:.1f}% of {stats['disk_total']}
║                                       ║
║  {EMOJIS['uptime']} <b>𝐔𝐩𝐭𝐢𝐦𝐞:</b> {uptime_str}
║  {EMOJIS['running']} <b>𝐑𝐮𝐧𝐧𝐢𝐧𝐠 𝐁𝐨𝐭𝐬:</b> {running_bots}
║  {EMOJIS['user']} <b>𝐀𝐜𝐭𝐢𝐯𝐞 𝐔𝐬𝐞𝐫𝐬:</b> {active_users_count}
║                                       ║
╚══════════════════════════════════════╝
"""
        return msg
    except Exception as e:
        logger.error(f"Error creating stats message: {e}")
        return f"❌ Error loading statistics: {str(e)[:100]}"

def is_process_running(process):
    """Check if a process is running"""
    try:
        if hasattr(process, 'pid'):
            proc = psutil.Process(process.pid)
            return proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE
    except (psutil.NoSuchProcess, AttributeError):
        pass
    return False

# ==================== FILE & FOLDER UTILITIES ====================

def ensure_directories():
    """Ensure all required directories exist"""
    from config import UPLOAD_BOTS_DIR, IROTECH_DIR, LOGS_DIR, IMAGES_DIR, TEMP_DIR
    
    directories = [
        UPLOAD_BOTS_DIR,
        IROTECH_DIR,
        LOGS_DIR,
        IMAGES_DIR,
        TEMP_DIR
    ]
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")
        except Exception as e:
            logger.error(f"Error creating directory {directory}: {e}")
    
    return True

def get_user_folder(user_id):
    """Get or create user's folder"""
    from config import UPLOAD_BOTS_DIR
    user_folder = os.path.join(UPLOAD_BOTS_DIR, str(user_id))
    os.makedirs(user_folder, exist_ok=True)
    return user_folder

def clean_filename(filename):
    """Clean filename to prevent path traversal"""
    # Remove directory components
    filename = os.path.basename(filename)
    # Remove unsafe characters
    filename = re.sub(r'[^\w\.\-]', '_', filename)
    return filename[:100]  # Limit length

def get_file_info(file_path):
    """Get file information"""
    try:
        stat = os.stat(file_path)
        return {
            'size': stat.st_size,
            'modified': datetime.fromtimestamp(stat.st_mtime),
            'created': datetime.fromtimestamp(stat.st_ctime)
        }
    except:
        return None

# ==================== CHANNEL VERIFICATION ====================

def check_channel_membership(bot, user_id, channel_username):
    """Check if user is member of a channel"""
    try:
        # Remove @ if present
        if channel_username.startswith('@'):
            channel_username = channel_username[1:]
        
        # Try to get chat member
        chat_member = bot.get_chat_member(f"@{channel_username}", user_id)
        
        # Check if user is member, admin, or creator
        return chat_member.status in ["member", "administrator", "creator"]
    except Exception as e:
        logger.error(f"Channel check error for {channel_username}: {e}")
        return False

def check_all_channels(bot, user_id, required_channels):
    """Check if user has joined all required channels"""
    not_joined = []
    
    for channel in required_channels:
        if not check_channel_membership(bot, user_id, channel):
            not_joined.append(channel)
    
    return not_joined

def create_channel_verification_message(bot, user_id, required_channels):
    """Create channel verification message with buttons"""
    not_joined = check_all_channels(bot, user_id, required_channels)
    
    if not not_joined:
        return None  # User has joined all channels
    
    from keyboard import get_channel_verification_keyboard
    
    text = f"""
╔══════════════════════════════════════╗
║    {EMOJIS['lock']} <b>ACCESS REQUIRED</b> {EMOJIS['lock']}            ║
╠══════════════════════════════════════╣
║                                       ║
║  {EMOJIS['channel']} <b>Join all channels to continue</b>   ║
║                                       ║
║  <b>Required Channels:</b>                ║
"""
    
    for i, channel in enumerate(required_channels, 1):
        status = f"{EMOJIS['success']}" if channel not in not_joined else f"{EMOJIS['error']}"
        text += f"║  {i}. {status} {channel}\n"
    
    text += f"""║                                       ║
╠══════════════════════════════════════╣
║  📌 After joining, click Verify      ║
╚══════════════════════════════════════╝
"""
    
    markup = get_channel_verification_keyboard(not_joined)
    return text, markup

# ==================== IMAGE FUNCTIONS ====================

def create_welcome_image():
    """Create a welcome image for the bot"""
    try:
        from config import IMAGES_DIR, YOUR_USERNAME
        
        # Create image
        img = Image.new('RGB', (800, 400), color='black')
        from PIL import ImageDraw
        
        d = ImageDraw.Draw(img)
        
        # Try to load a font
        try:
            from PIL import ImageFont
            font_large = ImageFont.truetype("arial.ttf", 40)
            font_medium = ImageFont.truetype("arial.ttf", 25)
        except:
            font_large = ImageFont.load_default()
            font_medium = ImageFont.load_default()
        
        # Draw text
        d.text((400, 100), "🤖 𝐄𝐗𝐔 𝐂𝐎𝐃𝐄𝐑 🦁", fill="white", font=font_large, anchor="mm")
        d.text((400, 180), "Advanced Bot Hosting Platform", fill="cyan", font=font_medium, anchor="mm")
        d.text((400, 230), "Upload • Run • Manage", fill="yellow", font=font_medium, anchor="mm")
        d.text((400, 280), f"Owner: {YOUR_USERNAME}", fill="green", font=font_medium, anchor="mm")
        
        # Save image
        image_path = os.path.join(IMAGES_DIR, "welcome.png")
        img.save(image_path)
        return image_path
    except Exception as e:
        logger.error(f"Error creating welcome image: {e}")
        return None

# ==================== PACKAGE INSTALLATION ====================

def attempt_install_pip(bot, module_name, message):
    """Attempt to install a Python package with animation"""
    from config import TELEGRAM_MODULES
    
    package_name = TELEGRAM_MODULES.get(module_name.lower(), module_name)
    if package_name is None:
        return False
    
    try:
        msg = send_spinner_animation(bot, message.chat.id, f"Installing {package_name}...", 2)
        
        command = [sys.executable, '-m', 'pip', 'install', package_name, '--quiet']
        result = subprocess.run(
            command, 
            capture_output=True, 
            text=True, 
            check=False,
            encoding='utf-8', 
            errors='ignore', 
            timeout=120
        )
        
        if result.returncode == 0:
            success_msg = f"✅ <b>Package Installed!</b>\n📦 <code>{package_name}</code> installed successfully!"
            try:
                bot.edit_message_text(
                    success_msg,
                    message.chat.id, 
                    msg.message_id, 
                    parse_mode='HTML'
                )
            except:
                bot.send_message(message.chat.id, success_msg, parse_mode='HTML')
            return True
        else:
            error_msg = result.stderr[:500] if result.stderr else result.stdout[:500]
            error_display = f"❌ <b>Installation Failed</b>\n<code>{error_msg[:200]}</code>"
            try:
                bot.edit_message_text(
                    error_display,
                    message.chat.id, 
                    msg.message_id, 
                    parse_mode='HTML'
                )
            except:
                pass
            return False
    except subprocess.TimeoutExpired:
        bot.send_message(message.chat.id, f"⏱️ Installation timed out for {package_name}")
        return False
    except Exception as e:
        logger.error(f"Install error: {e}")
        return False

def attempt_install_npm(bot, module_name, user_folder, message):
    """Attempt to install an npm package with animation"""
    try:
        msg = send_spinner_animation(bot, message.chat.id, f"Installing npm: {module_name}...", 2)
        
        command = ['npm', 'install', module_name, '--silent']
        result = subprocess.run(
            command, 
            capture_output=True, 
            text=True, 
            check=False,
            cwd=user_folder, 
            encoding='utf-8', 
            errors='ignore', 
            timeout=120
        )
        
        if result.returncode == 0:
            success_msg = f"✅ <b>NPM Package Installed!</b>\n📦 <code>{module_name}</code>"
            try:
                bot.edit_message_text(
                    success_msg,
                    message.chat.id, 
                    msg.message_id, 
                    parse_mode='HTML'
                )
            except:
                pass
            return True
        else:
            return False
    except FileNotFoundError:
        bot.send_message(message.chat.id, "❌ NPM not found! Install Node.js first.")
        return False
    except Exception as e:
        logger.error(f"NPM install error: {e}")
        return False

# ==================== VALIDATION FUNCTIONS ====================

def is_allowed_file(filename):
    """Check if file extension is allowed"""
    from config import ALLOWED_EXTENSIONS
    
    ext = filename.split('.')[-1].lower() if '.' in filename else ''
    return ext in ALLOWED_EXTENSIONS

def validate_file_size(file_size):
    """Validate file size"""
    from config import MAX_FILE_SIZE
    
    if file_size > MAX_FILE_SIZE:
        return False, f"File too large! Max {format_size(MAX_FILE_SIZE)}"
    return True, ""

# ==================== FORMATTING FUNCTIONS ====================

def format_time_delta(delta):
    """Format timedelta to readable string"""
    if isinstance(delta, str):
        return delta
    
    days = delta.days
    hours, remainder = divmod(delta.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 and days == 0:  # Only show seconds if less than a day
        parts.append(f"{seconds}s")
    
    return " ".join(parts) if parts else "0s"

def create_mini_bar(percentage, length=20):
    """Create a mini progress bar for stats"""
    filled = int((percentage / 100) * length)
    bar = '█' * filled + '░' * (length - filled)
    return f"[{bar}]"

# ==================== LOGGING UTILITIES ====================

def setup_logging():
    from config import LOGS_DIR, LOG_LEVEL, LOG_FORMAT
    import os
    import logging

    # 🔥 এই লাইনটাই missing ছিল
    os.makedirs(LOGS_DIR, exist_ok=True)

    log_file = os.path.join(LOGS_DIR, 'bot.log')

    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL),
        format=LOG_FORMAT,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )

    logger = logging.getLogger("EXU_CODER")
    logger.info("Logging setup complete")
    return logger
print("✅ utils.py loaded successfully!")