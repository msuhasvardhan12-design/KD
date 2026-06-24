#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Database module for KD MANAGER BOT
Handles all SQLite database operations
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import contextmanager

logger = logging.getLogger(__name__)

DB_NAME = 'bot_database.db'

@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Database error: {e}")
        raise
    finally:
        conn.close()

def init_db():
    """Initialize database with required tables."""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Groups table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                chat_id INTEGER PRIMARY KEY,
                chat_title TEXT,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                settings TEXT DEFAULT '{}'
            )
        ''')
        
        # Warnings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                user_id INTEGER,
                reason TEXT,
                warned_by INTEGER,
                warned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id) REFERENCES groups(chat_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        ''')
        
        # Filters table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS filters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                keyword TEXT,
                reply_text TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id) REFERENCES groups(chat_id),
                UNIQUE(chat_id, keyword)
            )
        ''')
        
        # Notes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                name TEXT,
                content TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id) REFERENCES groups(chat_id),
                UNIQUE(chat_id, name)
            )
        ''')
        
        # Rules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rules (
                chat_id INTEGER PRIMARY KEY,
                rules_text TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id) REFERENCES groups(chat_id)
            )
        ''')
        
        # Logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER,
                action_type TEXT,
                target_user_id INTEGER,
                admin_id INTEGER,
                reason TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (chat_id) REFERENCES groups(chat_id)
            )
        ''')
        
        conn.commit()
        logger.info("Database initialized successfully")

# ======================
# USER FUNCTIONS
# ======================

def add_user(user_id: int, username: Optional[str], first_name: str):
    """Add or update user in database."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (user_id, username, first_name, last_seen)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id) DO UPDATE SET
                    username = excluded.username,
                    first_name = excluded.first_name,
                    last_seen = CURRENT_TIMESTAMP
            ''', (user_id, username, first_name))
    except Exception as e:
        logger.error(f"Error adding user: {e}")

def get_user(user_id: int) -> Optional[Dict]:
    """Get user by ID."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    except Exception as e:
        logger.error(f"Error getting user: {e}")
        return None

def get_all_users() -> List[Dict]:
    """Get all users."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users')
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting all users: {e}")
        return []

# ======================
# GROUP FUNCTIONS
# ======================

def add_group(chat_id: int, chat_title: str):
    """Add or update group in database."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO groups (chat_id, chat_title)
                VALUES (?, ?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    chat_title = excluded.chat_title
            ''', (chat_id, chat_title))
    except Exception as e:
        logger.error(f"Error adding group: {e}")

def get_group(chat_id: int) -> Optional[Dict]:
    """Get group by chat ID."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM groups WHERE chat_id = ?', (chat_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    except Exception as e:
        logger.error(f"Error getting group: {e}")
        return None

def get_all_groups() -> List[Dict]:
    """Get all groups."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM groups')
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting all groups: {e}")
        return []

def get_group_settings(chat_id: int) -> Optional[Dict]:
    """Get group settings."""
    try:
        group = get_group(chat_id)
        if group and group.get('settings'):
            return json.loads(group['settings'])
        return {
            'welcome_enabled': True,
            'goodbye_enabled': False,
            'antiflood': True,
            'antilink': False,
            'max_warns': 3
        }
    except Exception as e:
        logger.error(f"Error getting group settings: {e}")
        return None

def update_group_settings(chat_id: int, settings: Dict):
    """Update group settings."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE groups SET settings = ? WHERE chat_id = ?
            ''', (json.dumps(settings), chat_id))
    except Exception as e:
        logger.error(f"Error updating group settings: {e}")

def set_welcome_message(chat_id: int, message: str):
    """Set custom welcome message for a group."""
    try:
        settings = get_group_settings(chat_id)
        if settings:
            settings['welcome_message'] = message
            update_group_settings(chat_id, settings)
    except Exception as e:
        logger.error(f"Error setting welcome message: {e}")

def toggle_welcome(chat_id: int, enabled: bool):
    """Toggle welcome messages."""
    try:
        settings = get_group_settings(chat_id)
        if settings:
            settings['welcome_enabled'] = enabled
            update_group_settings(chat_id, settings)
    except Exception as e:
        logger.error(f"Error toggling welcome: {e}")

# ======================
# WARNING FUNCTIONS
# ======================

def add_warning(chat_id: int, user_id: int, reason: str, warned_by: int) -> int:
    """Add a warning to a user and return total warning count."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO warnings (chat_id, user_id, reason, warned_by)
                VALUES (?, ?, ?, ?)
            ''', (chat_id, user_id, reason, warned_by))
            
            cursor.execute('''
                SELECT COUNT(*) as count FROM warnings
                WHERE chat_id = ? AND user_id = ?
            ''', (chat_id, user_id))
            
            result = cursor.fetchone()
            return result['count'] if result else 0
    except Exception as e:
        logger.error(f"Error adding warning: {e}")
        return 0

def get_warnings(chat_id: int, user_id: int) -> List[Dict]:
    """Get all warnings for a user."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM warnings
                WHERE chat_id = ? AND user_id = ?
                ORDER BY warned_at DESC
            ''', (chat_id, user_id))
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting warnings: {e}")
        return []

def reset_warnings(chat_id: int, user_id: int):
    """Reset all warnings for a user."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM warnings WHERE chat_id = ? AND user_id = ?
            ''', (chat_id, user_id))
    except Exception as e:
        logger.error(f"Error resetting warnings: {e}")

# ======================
# FILTER FUNCTIONS
# ======================

def add_filter(chat_id: int, keyword: str, reply_text: str):
    """Add a filter."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO filters (chat_id, keyword, reply_text)
                VALUES (?, ?, ?)
                ON CONFLICT(chat_id, keyword) DO UPDATE SET
                    reply_text = excluded.reply_text,
                    created_at = CURRENT_TIMESTAMP
            ''', (chat_id, keyword, reply_text))
    except Exception as e:
        logger.error(f"Error adding filter: {e}")

def remove_filter(chat_id: int, keyword: str) -> bool:
    """Remove a filter."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM filters WHERE chat_id = ? AND keyword = ?
            ''', (chat_id, keyword))
            return cursor.rowcount > 0
    except Exception as e:
        logger.error(f"Error removing filter: {e}")
        return False

def get_filters(chat_id: int) -> List[Dict]:
    """Get all filters for a chat."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM filters WHERE chat_id = ?
            ''', (chat_id,))
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting filters: {e}")
        return []

# ======================
# NOTE FUNCTIONS
# ======================

def add_note(chat_id: int, name: str, content: str):
    """Add a note."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO notes (chat_id, name, content)
                VALUES (?, ?, ?)
                ON CONFLICT(chat_id, name) DO UPDATE SET
                    content = excluded.content,
                    created_at = CURRENT_TIMESTAMP
            ''', (chat_id, name, content))
    except Exception as e:
        logger.error(f"Error adding note: {e}")

def get_note(chat_id: int, name: str) -> Optional[Dict]:
    """Get a specific note."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM notes WHERE chat_id = ? AND name = ?
            ''', (chat_id, name))
            row = cursor.fetchone()
            return dict(row) if row else None
    except Exception as e:
        logger.error(f"Error getting note: {e}")
        return None

def get_all_notes(chat_id: int) -> List[Dict]:
    """Get all notes for a chat."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM notes WHERE chat_id = ? ORDER BY name
            ''', (chat_id,))
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting all notes: {e}")
        return []

def remove_note(chat_id: int, name: str) -> bool:
    """Remove a note."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM notes WHERE chat_id = ? AND name = ?
            ''', (chat_id, name))
            return cursor.rowcount > 0
    except Exception as e:
        logger.error(f"Error removing note: {e}")
        return False

# ======================
# RULES FUNCTIONS
# ======================

def set_rules(chat_id: int, rules_text: str):
    """Set rules for a group."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO rules (chat_id, rules_text)
                VALUES (?, ?)
                ON CONFLICT(chat_id) DO UPDATE SET
                    rules_text = excluded.rules_text,
                    updated_at = CURRENT_TIMESTAMP
            ''', (chat_id, rules_text))
    except Exception as e:
        logger.error(f"Error setting rules: {e}")

def get_rules(chat_id: int) -> Optional[str]:
    """Get rules for a group."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT rules_text FROM rules WHERE chat_id = ?
            ''', (chat_id,))
            row = cursor.fetchone()
            return row['rules_text'] if row else None
    except Exception as e:
        logger.error(f"Error getting rules: {e}")
        return None

# ======================
# LOG FUNCTIONS
# ======================

def log_action(chat_id: int, action_type: str, target_user_id: int, admin_id: int, reason: str):
    """Log an admin action."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO logs (chat_id, action_type, target_user_id, admin_id, reason)
                VALUES (?, ?, ?, ?, ?)
            ''', (chat_id, action_type, target_user_id, admin_id, reason))
    except Exception as e:
        logger.error(f"Error logging action: {e}")

def get_logs(chat_id: int, limit: int = 50) -> List[Dict]:
    """Get recent logs for a chat."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT * FROM logs WHERE chat_id = ?
                ORDER BY timestamp DESC LIMIT ?
            ''', (chat_id, limit))
            return [dict(row) for row in cursor.fetchall()]
    except Exception as e:
        logger.error(f"Error getting logs: {e}")
        return []

# ======================
# STATISTICS FUNCTIONS
# ======================

def get_statistics() -> Dict[str, int]:
    """Get bot statistics."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) as count FROM users')
            users_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM groups')
            groups_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM warnings')
            warnings_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM filters')
            filters_count = cursor.fetchone()['count']
            
            cursor.execute('SELECT COUNT(*) as count FROM notes')
            notes_count = cursor.fetchone()['count']
            
            return {
                'users': users_count,
                'groups': groups_count,
                'warnings': warnings_count,
                'filters': filters_count,
                'notes': notes_count
            }
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return {
            'users': 0,
            'groups': 0,
            'warnings': 0,
            'filters': 0,
            'notes': 0
        }

# ======================
# CLEANUP FUNCTIONS
# ======================

def cleanup_old_logs(days: int = 30):
    """Delete logs older than specified days."""
    try:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                DELETE FROM logs WHERE timestamp < datetime('now', '-' || ? || ' days')
            ''', (days,))
            logger.info(f"Cleaned up {cursor.rowcount} old log entries")
    except Exception as e:
        logger.error(f"Error cleaning up logs: {e}")

def backup_database(backup_path: str):
    """Create a backup of the database."""
    try:
        import shutil
        shutil.copy2(DB_NAME, backup_path)
        logger.info(f"Database backed up to {backup_path}")
        return True
    except Exception as e:
        logger.error(f"Error backing up database: {e}")
        return False
