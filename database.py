# -*- coding: utf-8 -*-
# 📄 database.py - All database operations

import os
import sqlite3
import logging
from datetime import datetime
from typing import Optional, List, Dict, Tuple

from config import DATABASE_PATH, BASE_DIR, REQUIRED_CHANNELS

# Initialize logger
logger = logging.getLogger(__name__)

# ==================== DATABASE CONNECTION ====================

def get_db_connection():
    """Get database connection with proper settings"""
    try:
        # Ensure database directory exists
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        
        conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        return conn
    except Exception as e:
        logger.error(f"Database connection error: {e}")
        raise

# ==================== DATABASE INITIALIZATION ====================

def init_db():
    """Initialize the database with required tables"""
    logger.info(f"Initializing database at: {DATABASE_PATH}")
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Table 1: User subscriptions
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                user_id INTEGER PRIMARY KEY,
                expiry TEXT,
                plan_type TEXT DEFAULT 'free',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table 2: User files
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                file_name TEXT,
                file_type TEXT,
                file_size INTEGER DEFAULT 0,
                upload_time TEXT,
                last_modified TEXT,
                FOREIGN KEY (user_id) REFERENCES subscriptions (user_id),
                UNIQUE(user_id, file_name)
            )
        ''')
        
        # Table 3: Active users
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS active_users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                first_seen TEXT,
                last_seen TEXT,
                total_files INTEGER DEFAULT 0,
                total_uploads INTEGER DEFAULT 0,
                last_upload TEXT
            )
        ''')
        
        # Table 4: Admins
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                added_by INTEGER,
                added_time TEXT,
                permissions TEXT DEFAULT 'all'
            )
        ''')
        
        # Table 5: Bot logs
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT,
                details TEXT,
                timestamp TEXT,
                ip_address TEXT DEFAULT 'unknown'
            )
        ''')
        
        # Table 6: Running scripts
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS running_scripts (
                script_key TEXT PRIMARY KEY,
                user_id INTEGER,
                file_name TEXT,
                script_type TEXT DEFAULT 'python',
                start_time TEXT,
                pid INTEGER,
                status TEXT DEFAULT 'running',
                log_path TEXT,
                FOREIGN KEY (user_id) REFERENCES active_users (user_id)
            )
        ''')
        
        # Table 7: Required channels
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS required_channels (
                channel_id TEXT PRIMARY KEY,
                channel_name TEXT,
                added_by INTEGER,
                added_time TEXT DEFAULT CURRENT_TIMESTAMP,
                is_active INTEGER DEFAULT 1
            )
        ''')
        
        # Table 8: Admin channels
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS admin_channels (
                channel_id TEXT PRIMARY KEY,
                channel_name TEXT,
                added_by INTEGER,
                added_time TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Table 9: System settings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_settings (
                key TEXT PRIMARY KEY,
                value TEXT,
                description TEXT,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert default settings
        default_settings = [
            ('bot_version', '2.0.0', 'Current bot version'),
            ('maintenance_mode', '0', 'Bot maintenance mode'),
            ('max_file_size', '10485760', 'Maximum file size in bytes (10MB)'),
            ('free_user_limit', '10', 'Free user file limit'),
            ('subscribed_user_limit', '15', 'Subscribed user file limit'),
            ('admin_limit', '999', 'Admin file limit'),
            ('auto_cleanup_days', '30', 'Auto cleanup old files after days')
        ]
        
        cursor.executemany('''
            INSERT OR IGNORE INTO system_settings (key, value, description)
            VALUES (?, ?, ?)
        ''', default_settings)
        
        # Insert default admin (owner)
        from config import OWNER_ID, ADMIN_ID
        cursor.execute('INSERT OR IGNORE INTO admins (user_id, added_by, added_time) VALUES (?, ?, ?)',
                     (OWNER_ID, OWNER_ID, datetime.now().isoformat()))
        
        if ADMIN_ID != OWNER_ID:
            cursor.execute('INSERT OR IGNORE INTO admins (user_id, added_by, added_time) VALUES (?, ?, ?)',
                         (ADMIN_ID, OWNER_ID, datetime.now().isoformat()))
        
        # Insert default required channels
        for channel in REQUIRED_CHANNELS:
            cursor.execute('''
                INSERT OR IGNORE INTO required_channels (channel_id, channel_name, added_by)
                VALUES (?, ?, ?)
            ''', (channel, channel, OWNER_ID))
        
        conn.commit()
        conn.close()
        
        logger.info("✅ Database initialized successfully.")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database initialization error: {e}", exc_info=True)
        return False

# ==================== USER MANAGEMENT ====================

def save_active_user(user_id: int, username: str = None, first_name: str = None, last_name: str = None):
    """Save or update active user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        
        cursor.execute('''
            INSERT INTO active_users (user_id, username, first_name, last_name, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                username = COALESCE(?, username),
                first_name = COALESCE(?, first_name),
                last_name = COALESCE(?, last_name),
                last_seen = ?
        ''', (user_id, username, first_name, last_name, now, now,
              username, first_name, last_name, now))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error saving active user {user_id}: {e}")
        return False

def get_user_info(user_id: int):
    """Get user information"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM active_users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
        
        conn.close()
        return dict(user) if user else None
    except Exception as e:
        logger.error(f"Error getting user info {user_id}: {e}")
        return None

def count_active_users():
    """Count total active users"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM active_users')
        count = cursor.fetchone()['count']
        
        conn.close()
        return count
    except Exception as e:
        logger.error(f"Error counting users: {e}")
        return 0

# ==================== FILE MANAGEMENT ====================

def save_user_file(user_id: int, file_name: str, file_type: str, file_size: int = 0):
    """Save file info to database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        now = datetime.now().isoformat()
        
        cursor.execute('''
            INSERT OR REPLACE INTO user_files 
            (user_id, file_name, file_type, file_size, upload_time, last_modified)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, file_name, file_type, file_size, now, now))
        
        # Update user's file count
        cursor.execute('''
            UPDATE active_users 
            SET total_files = (
                SELECT COUNT(*) FROM user_files WHERE user_id = ?
            ),
            total_uploads = total_uploads + 1,
            last_upload = ?
            WHERE user_id = ?
        ''', (user_id, now, user_id))
        
        conn.commit()
        conn.close()
        
        log_action(user_id, "FILE_UPLOAD", f"Uploaded {file_name} ({file_size} bytes)")
        return True
    except Exception as e:
        logger.error(f"Error saving file to DB: {e}")
        return False

def remove_user_file(user_id: int, file_name: str):
    """Remove file from database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM user_files WHERE user_id = ? AND file_name = ?', 
                      (user_id, file_name))
        
        # Update user's file count
        cursor.execute('''
            UPDATE active_users 
            SET total_files = (
                SELECT COUNT(*) FROM user_files WHERE user_id = ?
            )
            WHERE user_id = ?
        ''', (user_id, user_id))
        
        conn.commit()
        conn.close()
        
        log_action(user_id, "FILE_DELETE", f"Deleted {file_name}")
        return True
    except Exception as e:
        logger.error(f"Error removing file from DB: {e}")
        return False

def get_user_files(user_id: int) -> List[Dict]:
    """Get all files for a user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT file_name, file_type, file_size, upload_time 
            FROM user_files 
            WHERE user_id = ? 
            ORDER BY upload_time DESC
        ''', (user_id,))
        
        files = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return files
    except Exception as e:
        logger.error(f"Error getting user files {user_id}: {e}")
        return []

def get_user_file_count(user_id: int) -> int:
    """Get number of files uploaded by user"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT COUNT(*) as count FROM user_files WHERE user_id = ?', (user_id,))
        count = cursor.fetchone()['count']
        
        conn.close()
        return count
    except Exception as e:
        logger.error(f"Error getting file count {user_id}: {e}")
        return 0

def get_file_info(user_id: int, file_name: str):
    """Get specific file information"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM user_files 
            WHERE user_id = ? AND file_name = ?
        ''', (user_id, file_name))
        
        file_info = cursor.fetchone()
        conn.close()
        return dict(file_info) if file_info else None
    except Exception as e:
        logger.error(f"Error getting file info {user_id}/{file_name}: {e}")
        return None

# ==================== SUBSCRIPTION MANAGEMENT ====================

def save_subscription(user_id: int, expiry_date: datetime, plan_type: str = "premium"):
    """Save subscription to database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO subscriptions (user_id, expiry, plan_type, updated_at)
            VALUES (?, ?, ?, ?)
        ''', (user_id, expiry_date.isoformat(), plan_type, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error saving subscription for {user_id}: {e}")
        return False

def get_subscription(user_id: int):
    """Get user's subscription info"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM subscriptions WHERE user_id = ?', (user_id,))
        subscription = cursor.fetchone()
        
        conn.close()
        
        if subscription:
            sub_dict = dict(subscription)
            # Parse expiry date
            if sub_dict['expiry']:
                sub_dict['expiry_date'] = datetime.fromisoformat(sub_dict['expiry'])
                sub_dict['is_active'] = sub_dict['expiry_date'] > datetime.now()
            else:
                sub_dict['expiry_date'] = None
                sub_dict['is_active'] = False
            return sub_dict
        return None
    except Exception as e:
        logger.error(f"Error getting subscription {user_id}: {e}")
        return None

def is_user_subscribed(user_id: int) -> bool:
    """Check if user has active subscription"""
    subscription = get_subscription(user_id)
    return subscription and subscription.get('is_active', False)

def get_all_subscriptions(active_only: bool = True):
    """Get all subscriptions"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if active_only:
            cursor.execute('''
                SELECT s.*, a.username, a.first_name 
                FROM subscriptions s
                LEFT JOIN active_users a ON s.user_id = a.user_id
                WHERE s.expiry > datetime('now')
                ORDER BY s.expiry DESC
            ''')
        else:
            cursor.execute('''
                SELECT s.*, a.username, a.first_name 
                FROM subscriptions s
                LEFT JOIN active_users a ON s.user_id = a.user_id
                ORDER BY s.expiry DESC
            ''')
        
        subscriptions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return subscriptions
    except Exception as e:
        logger.error(f"Error getting all subscriptions: {e}")
        return []

# ==================== ADMIN MANAGEMENT ====================

def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT 1 FROM admins WHERE user_id = ?', (user_id,))
        is_admin = cursor.fetchone() is not None
        
        conn.close()
        return is_admin
    except Exception as e:
        logger.error(f"Error checking admin status {user_id}: {e}")
        return False

def add_admin(user_id: int, added_by: int) -> bool:
    """Add new admin"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO admins (user_id, added_by, added_time)
            VALUES (?, ?, ?)
        ''', (user_id, added_by, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
        log_action(added_by, "ADD_ADMIN", f"Added admin {user_id}")
        return True
    except Exception as e:
        logger.error(f"Error adding admin {user_id}: {e}")
        return False

def remove_admin(user_id: int, removed_by: int) -> bool:
    """Remove admin (cannot remove owner)"""
    try:
        from config import OWNER_ID
        if user_id == OWNER_ID:
            return False  # Cannot remove owner
            
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM admins WHERE user_id = ?', (user_id,))
        
        conn.commit()
        conn.close()
        
        log_action(removed_by, "REMOVE_ADMIN", f"Removed admin {user_id}")
        return True
    except Exception as e:
        logger.error(f"Error removing admin {user_id}: {e}")
        return False

def get_all_admins():
    """Get all admins"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT a.*, u.username, u.first_name 
            FROM admins a
            LEFT JOIN active_users u ON a.user_id = u.user_id
            ORDER BY a.added_time
        ''')
        
        admins = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return admins
    except Exception as e:
        logger.error(f"Error getting all admins: {e}")
        return []

# ==================== CHANNEL MANAGEMENT ====================

def save_required_channel(channel_id: str, added_by: int) -> bool:
    """Save required channel to database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO required_channels (channel_id, channel_name, added_by, added_time)
            VALUES (?, ?, ?, ?)
        ''', (channel_id, channel_id, added_by, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error saving required channel {channel_id}: {e}")
        return False

def remove_required_channel(channel_id: str) -> bool:
    """Remove required channel from database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM required_channels WHERE channel_id = ?', (channel_id,))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error removing required channel {channel_id}: {e}")
        return False

def get_required_channels() -> List[str]:
    """Get all required channels"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT channel_id FROM required_channels WHERE is_active = 1')
        channels = [row['channel_id'] for row in cursor.fetchall()]
        
        conn.close()
        return channels
    except Exception as e:
        logger.error(f"Error getting required channels: {e}")
        return []

def save_admin_channel(channel_id: str, added_by: int) -> bool:
    """Save admin channel to database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR IGNORE INTO admin_channels (channel_id, channel_name, added_by, added_time)
            VALUES (?, ?, ?, ?)
        ''', (channel_id, channel_id, added_by, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error saving admin channel {channel_id}: {e}")
        return False

def get_admin_channels() -> List[str]:
    """Get all admin channels"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT channel_id FROM admin_channels')
        channels = [row['channel_id'] for row in cursor.fetchall()]
        
        conn.close()
        return channels
    except Exception as e:
        logger.error(f"Error getting admin channels: {e}")
        return []

# ==================== SCRIPT MANAGEMENT ====================

def save_running_script(script_key: str, user_id: int, file_name: str, pid: int, 
                       script_type: str = "python", log_path: str = None):
    """Save running script info"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO running_scripts 
            (script_key, user_id, file_name, script_type, start_time, pid, log_path)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (script_key, user_id, file_name, script_type, 
              datetime.now().isoformat(), pid, log_path))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error saving running script {script_key}: {e}")
        return False

def remove_running_script(script_key: str):
    """Remove running script info"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM running_scripts WHERE script_key = ?', (script_key,))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error removing running script {script_key}: {e}")
        return False

def get_running_scripts(user_id: int = None):
    """Get running scripts (all or for specific user)"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        if user_id:
            cursor.execute('''
                SELECT * FROM running_scripts 
                WHERE user_id = ? AND status = 'running'
                ORDER BY start_time DESC
            ''', (user_id,))
        else:
            cursor.execute('''
                SELECT r.*, u.username 
                FROM running_scripts r
                LEFT JOIN active_users u ON r.user_id = u.user_id
                WHERE r.status = 'running'
                ORDER BY r.start_time DESC
            ''')
        
        scripts = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return scripts
    except Exception as e:
        logger.error(f"Error getting running scripts: {e}")
        return []

# ==================== LOGGING ====================

def log_action(user_id: int, action: str, details: str, ip_address: str = "unknown"):
    """Log user action to database"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO bot_logs (user_id, action, details, timestamp, ip_address)
            VALUES (?, ?, ?, ?, ?)
        ''', (user_id, action, details, datetime.now().isoformat(), ip_address))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error logging action: {e}")
        return False

def get_recent_logs(limit: int = 50):
    """Get recent logs"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT l.*, u.username 
            FROM bot_logs l
            LEFT JOIN active_users u ON l.user_id = u.user_id
            ORDER BY l.timestamp DESC
            LIMIT ?
        ''', (limit,))
        
        logs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return logs
    except Exception as e:
        logger.error(f"Error getting recent logs: {e}")
        return []

# ==================== SYSTEM SETTINGS ====================

def get_setting(key: str, default: str = None):
    """Get system setting"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT value FROM system_settings WHERE key = ?', (key,))
        result = cursor.fetchone()
        
        conn.close()
        return result['value'] if result else default
    except Exception as e:
        logger.error(f"Error getting setting {key}: {e}")
        return default

def update_setting(key: str, value: str):
    """Update system setting"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO system_settings (key, value, updated_at)
            VALUES (?, ?, ?)
        ''', (key, value, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error updating setting {key}: {e}")
        return False

# ==================== DATA LOADING ====================

def load_data_into_memory():
    """Load data from database into memory for quick access"""
    try:
        from app import user_subscriptions, user_files, admin_ids, REQUIRED_CHANNELS, ADMIN_CHANNELS
        
        # Clear existing data
        user_subscriptions.clear()
        user_files.clear()
        admin_ids.clear()
        REQUIRED_CHANNELS.clear()
        ADMIN_CHANNELS.clear()
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Load subscriptions
        cursor.execute('SELECT user_id, expiry FROM subscriptions')
        for row in cursor.fetchall():
            try:
                user_subscriptions[row['user_id']] = {
                    'expiry': datetime.fromisoformat(row['expiry']),
                    'is_active': datetime.fromisoformat(row['expiry']) > datetime.now()
                }
            except:
                pass
        
        # Load user files
        cursor.execute('SELECT user_id, file_name, file_type FROM user_files')
        for row in cursor.fetchall():
            user_id = row['user_id']
            if user_id not in user_files:
                user_files[user_id] = []
            user_files[user_id].append((row['file_name'], row['file_type']))
        
        # Load admins
        cursor.execute('SELECT user_id FROM admins')
        admin_ids.update(row['user_id'] for row in cursor.fetchall())
        
        # Load required channels
        cursor.execute('SELECT channel_id FROM required_channels WHERE is_active = 1')
        REQUIRED_CHANNELS.extend(row['channel_id'] for row in cursor.fetchall())
        
        # Load admin channels
        cursor.execute('SELECT channel_id FROM admin_channels')
        ADMIN_CHANNELS.extend(row['channel_id'] for row in cursor.fetchall())
        
        conn.close()
        
        logger.info(f"✅ Data loaded: {len(user_subscriptions)} subs, {sum(len(f) for f in user_files.values())} files, {len(admin_ids)} admins")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error loading data: {e}", exc_info=True)
        return False

# ==================== CLEANUP ====================

def cleanup_old_data(days: int = 30):
    """Cleanup old data"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Clean old logs
        cursor.execute('DELETE FROM bot_logs WHERE date(timestamp) < date("now", ?)', (f"-{days} days",))
        
        # Clean inactive users (no activity for 90 days)
        cursor.execute('''
            DELETE FROM active_users 
            WHERE date(last_seen) < date("now", "-90 days")
            AND user_id NOT IN (SELECT user_id FROM subscriptions WHERE expiry > date("now"))
            AND user_id NOT IN (SELECT user_id FROM admins)
        ''')
        
        conn.commit()
        conn.close()
        
        logger.info(f"✅ Cleaned up data older than {days} days")
        return True
    except Exception as e:
        logger.error(f"Error cleaning up data: {e}")
        return False

print("✅ database.py loaded successfully!")