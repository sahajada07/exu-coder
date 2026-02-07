# -*- coding: utf-8 -*-
# 📄 keyboard.py - All inline and reply keyboards

from telebot import types
from config import EMOJIS

# ==================== MAIN MENU KEYBOARDS ====================

def get_main_keyboard(user_id, is_admin=False, is_owner=False):
    """
    Get main menu keyboard based on user role
    """
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    
    if is_owner or is_admin:
        # Owner/Admin keyboard
        markup.row(
            f"{EMOJIS['channel']} Updates Channel",
            f"{EMOJIS['upload']} Upload File"
        )
        markup.row(
            f"{EMOJIS['folder']} Check Files",
            f"{EMOJIS['running']} Running Bots"
        )
        markup.row(
            f"{EMOJIS['speed']} Bot Speed",
            f"{EMOJIS['stats']} Statistics"
        )
        markup.row(
            f"{EMOJIS['subscribe']} Subscriptions",
            f"{EMOJIS['broadcast']} Broadcast"
        )
        markup.row(
            f"{EMOJIS['lock']} Lock Bot",
            f"{EMOJIS['admin']} Admin Panel"
        )
        markup.row(f"{EMOJIS['contact']} Contact Owner")
    else:
        # Regular user keyboard
        markup.row(
            f"{EMOJIS['channel']} Updates Channel",
            f"{EMOJIS['upload']} Upload File"
        )
        markup.row(
            f"{EMOJIS['folder']} Check Files",
            f"{EMOJIS['running']} My Running Bots"
        )
        markup.row(
            f"{EMOJIS['speed']} Bot Speed",
            f"{EMOJIS['stats']} My Stats"
        )
        markup.row(f"{EMOJIS['contact']} Contact Owner")
    
    return markup

# ==================== FILE ACTION KEYBOARDS ====================

def get_file_actions_keyboard(file_name, is_running=False, file_type="py"):
    """
    Get inline keyboard for file actions
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    if is_running:
        # Running file actions
        markup.add(
            types.InlineKeyboardButton(
                f"{EMOJIS['stopped']} Stop", 
                callback_data=f"stop_{file_name}"
            ),
            types.InlineKeyboardButton(
                f"📋 Logs", 
                callback_data=f"logs_{file_name}"
            )
        )
        markup.add(
            types.InlineKeyboardButton(
                f"🔄 Restart", 
                callback_data=f"restart_{file_name}"
            ),
            types.InlineKeyboardButton(
                f"{EMOJIS['folder']} Back", 
                callback_data="back_to_files"
            )
        )
    else:
        # Stopped file actions
        markup.add(
            types.InlineKeyboardButton(
                f"{EMOJIS['running']} Run", 
                callback_data=f"run_{file_name}"
            ),
            types.InlineKeyboardButton(
                f"{EMOJIS['error']} Delete", 
                callback_data=f"delete_{file_name}"
            )
        )
        
        if file_type in ['py', 'js']:
            markup.add(
                types.InlineKeyboardButton(
                    f"{EMOJIS['download']} Download", 
                    callback_data=f"download_{file_name}"
                ),
                types.InlineKeyboardButton(
                    f"📝 Edit", 
                    callback_data=f"edit_{file_name}"
                )
            )
        else:
            markup.add(
                types.InlineKeyboardButton(
                    f"{EMOJIS['download']} Download", 
                    callback_data=f"download_{file_name}"
                )
            )
        
        markup.add(
            types.InlineKeyboardButton(
                f"{EMOJIS['folder']} Back", 
                callback_data="back_to_files"
            )
        )
    
    return markup

def get_file_confirmation_keyboard(file_name, action="delete"):
    """
    Get confirmation keyboard for file actions
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    if action == "delete":
        markup.add(
            types.InlineKeyboardButton(
                f"✅ Yes, Delete", 
                callback_data=f"confirm_delete_{file_name}"
            ),
            types.InlineKeyboardButton(
                f"❌ Cancel", 
                callback_data=f"cancel_delete_{file_name}"
            )
        )
    elif action == "stop":
        markup.add(
            types.InlineKeyboardButton(
                f"🛑 Force Stop", 
                callback_data=f"force_stop_{file_name}"
            ),
            types.InlineKeyboardButton(
                f"❌ Cancel", 
                callback_data=f"cancel_stop_{file_name}"
            )
        )
    
    markup.add(
        types.InlineKeyboardButton(
            f"{EMOJIS['folder']} Back to Files", 
            callback_data="back_to_files"
        )
    )
    
    return markup

# ==================== CHANNEL VERIFICATION KEYBOARDS ====================

def get_channel_verification_keyboard(not_joined_channels):
    """
    Get keyboard for channel verification
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Add channel buttons
    buttons = []
    for channel in not_joined_channels:
        channel_clean = channel.replace('@', '')
        buttons.append(types.InlineKeyboardButton(
            f"{EMOJIS['channel']} Join {channel_clean[:10]}",
            url=f"https://t.me/{channel_clean}"
        ))
    
    # Add buttons in rows of 2
    for i in range(0, len(buttons), 2):
        if i+1 < len(buttons):
            markup.row(buttons[i], buttons[i+1])
        else:
            markup.row(buttons[i])
    
    # Add verify button
    markup.row(types.InlineKeyboardButton(
        f"{EMOJIS['success']} Verify & Continue", 
        callback_data="verify_channels"
    ))
    
    return markup

# ==================== ADMIN PANEL KEYBOARDS ====================

def get_admin_panel_keyboard():
    """
    Get admin panel keyboard
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    markup.add(
        types.InlineKeyboardButton(
            f"{EMOJIS['stopped']} Stop All Bots", 
            callback_data="admin_stopall"
        ),
        types.InlineKeyboardButton(
            f"{EMOJIS['channel']} Manage Channels", 
            callback_data="admin_channels"
        )
    )
    
    markup.add(
        types.InlineKeyboardButton(
            f"{EMOJIS['stats']} Full Statistics", 
            callback_data="admin_fullstats"
        ),
        types.InlineKeyboardButton(
            f"📋 View Logs", 
            callback_data="admin_logs"
        )
    )
    
    markup.add(
        types.InlineKeyboardButton(
            f"👥 User Management", 
            callback_data="admin_users"
        ),
        types.InlineKeyboardButton(
            f"💳 Subscription Management", 
            callback_data="admin_subscriptions"
        )
    )
    
    return markup

def get_channel_management_keyboard():
    """
    Get keyboard for channel management
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    markup.add(
        types.InlineKeyboardButton(
            f"➕ Add Required Channel", 
            callback_data="add_required_channel"
        ),
        types.InlineKeyboardButton(
            f"➖ Remove Required Channel", 
            callback_data="remove_required_channel"
        )
    )
    
    markup.add(
        types.InlineKeyboardButton(
            f"📋 View Required Channels", 
            callback_data="view_required_channels"
        ),
        types.InlineKeyboardButton(
            f"👑 Back to Admin", 
            callback_data="back_to_admin"
        )
    )
    
    return markup

def get_channel_list_keyboard(channels, action_prefix="remove_channel_"):
    """
    Get keyboard with list of channels
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    for channel in channels:
        markup.add(types.InlineKeyboardButton(
            f"❌ {channel}",
            callback_data=f"{action_prefix}{channel}"
        ))
    
    markup.add(types.InlineKeyboardButton(
        f"{EMOJIS['folder']} Back", 
        callback_data="admin_channels"
    ))
    
    return markup

# ==================== SUBSCRIPTION KEYBOARDS ====================

def get_subscription_plans_keyboard():
    """
    Get subscription plans keyboard
    """
    markup = types.InlineKeyboardMarkup(row_width=1)
    
    markup.add(types.InlineKeyboardButton(
        f"💰 Weekly Plan - ৳50", 
        callback_data="subscribe_weekly"
    ))
    
    markup.add(types.InlineKeyboardButton(
        f"💰 Monthly Plan - ৳150", 
        callback_data="subscribe_monthly"
    ))
    
    markup.add(types.InlineKeyboardButton(
        f"💰 Premium Plan - ৳1000", 
        callback_data="subscribe_premium"
    ))
    
    markup.add(types.InlineKeyboardButton(
        f"{EMOJIS['folder']} Back to Main", 
        callback_data="back_to_main"
    ))
    
    return markup

# ==================== NAVIGATION KEYBOARDS ====================

def get_back_keyboard(back_to="main"):
    """
    Get simple back button keyboard
    """
    markup = types.InlineKeyboardMarkup()
    
    if back_to == "main":
        markup.add(types.InlineKeyboardButton(
            f"{EMOJIS['folder']} Back to Main", 
            callback_data="back_to_main"
        ))
    elif back_to == "files":
        markup.add(types.InlineKeyboardButton(
            f"{EMOJIS['folder']} Back to Files", 
            callback_data="back_to_files"
        ))
    elif back_to == "admin":
        markup.add(types.InlineKeyboardButton(
            f"👑 Back to Admin", 
            callback_data="back_to_admin"
        ))
    
    return markup

# ==================== UPLOAD SUCCESS KEYBOARD ====================

def get_upload_success_keyboard(file_name, file_ext):
    """
    Get keyboard after successful upload
    """
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    if file_ext in ['py', 'js']:
        markup.add(
            types.InlineKeyboardButton(
                f"{EMOJIS['running']} Run Now", 
                callback_data=f"run_{file_name}"
            ),
            types.InlineKeyboardButton(
                f"{EMOJIS['folder']} View Files", 
                callback_data="back_to_files"
            )
        )
    else:
        markup.add(types.InlineKeyboardButton(
            f"{EMOJIS['folder']} View Files", 
            callback_data="back_to_files"
        ))
    
    return markup

# ==================== UTILITY FUNCTIONS ====================

def create_inline_url_button(text, url):
    """Create a simple inline URL button"""
    return types.InlineKeyboardButton(text=text, url=url)

def create_inline_callback_button(text, callback_data):
    """Create a simple inline callback button"""
    return types.InlineKeyboardButton(text=text, callback_data=callback_data)

def create_inline_row(*buttons):
    """Create a row of inline buttons"""
    return types.InlineKeyboardRow(*buttons)

print("✅ keyboard.py loaded successfully!")