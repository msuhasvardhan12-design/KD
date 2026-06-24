#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
KD MANAGER BOT - Professional Telegram Group Management Bot
Owner: @KD853
Developer: @KD853
Version: 2.0
"""

import os
import logging
import asyncio
import re
import time
from datetime import datetime, timedelta
from typing import Optional, Dict, List
from collections import defaultdict

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
    ChatPermissions, ChatMemberAdministrator, ChatMemberOwner
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)
from telegram.constants import ParseMode, ChatType, ChatMemberStatus
from telegram.error import TelegramError, Forbidden, BadRequest

import database as db

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Bot Configuration
TOKEN = os.environ.get('BOT_TOKEN', "8886613999:AAHo-1PkHM6n6sqCAJQ3wSONhnXxZDEKzig")
OWNER_ID = int(os.environ.get('OWNER_ID', 8994613565,1630422629)) # @KD853
OWNER_USERNAME = "@KD853"

# Anti-spam configuration
FLOOD_LIMIT = 5  # messages
FLOOD_TIME = 5  # seconds
flood_tracker: Dict[int, List[float]] = defaultdict(list)

# Rate limiting
rate_limit_tracker: Dict[int, float] = {}
RATE_LIMIT_DELAY = 2  # seconds

# ======================
# UTILITY FUNCTIONS
# ======================

def escape_markdown(text: str) -> str:
    """Escape markdown special characters."""
    escape_chars = r'_*[]()~`>#+-=|{}.!'
    return ''.join('\\' + char if char in escape_chars else char for char in text)

def format_welcome_message(text: str, user) -> str:
    """Format welcome message with user details."""
    replacements = {
        '{first_name}': escape_markdown(user.first_name),
        '{last_name}': escape_markdown(user.last_name or ''),
        '{username}': f"@{user.username}" if user.username else escape_markdown(user.first_name),
        '{mention}': f"[{escape_markdown(user.first_name)}](tg://user?id={user.id})",
        '{id}': str(user.id),
    }
    
    for key, value in replacements.items():
        text = text.replace(key, value)
    
    return text

async def is_user_admin(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    """Check if user is admin in the chat."""
    try:
        chat_id = update.effective_chat.id
        member = await context.bot.get_chat_member(chat_id, user_id)
        return member.status in [ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER]
    except Exception as e:
        logger.error(f"Error checking admin status: {e}")
        return False

async def is_bot_admin(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    """Check if bot is admin in the chat."""
    try:
        chat_id = update.effective_chat.id
        bot_member = await context.bot.get_chat_member(chat_id, context.bot.id)
        return bot_member.status == ChatMemberStatus.ADMINISTRATOR
    except Exception as e:
        logger.error(f"Error checking bot admin status: {e}")
        return False

def check_rate_limit(user_id: int) -> bool:
    """Check if user is rate limited."""
    current_time = time.time()
    last_command = rate_limit_tracker.get(user_id, 0)
    
    if current_time - last_command < RATE_LIMIT_DELAY:
        return False
    
    rate_limit_tracker[user_id] = current_time
    return True

def check_flood(user_id: int, chat_id: int) -> bool:
    """Check if user is flooding."""
    key = f"{chat_id}_{user_id}"
    current_time = time.time()
    
    # Clean old messages
    flood_tracker[key] = [t for t in flood_tracker[key] if current_time - t < FLOOD_TIME]
    
    # Add current message
    flood_tracker[key].append(current_time)
    
    return len(flood_tracker[key]) > FLOOD_LIMIT

# ======================
# KEYBOARD LAYOUTS
# ======================

def get_start_keyboard(bot_username: str = "KDManagerBot") -> InlineKeyboardMarkup:
    """Get colorful start menu keyboard for private chat."""
    keyboard = [
        [
            InlineKeyboardButton("➕ Add Me To Group", url=f"https://t.me/{bot_username}?startgroup=true")
        ],
        [
            InlineKeyboardButton("📚 Commands", callback_data="help"),
            InlineKeyboardButton("ℹ️ About", callback_data="about")
        ],
        [
            InlineKeyboardButton("📊 Stats", callback_data="stats"),
            InlineKeyboardButton("🔧 Settings", callback_data="settings")
        ],
        [
            InlineKeyboardButton("👑 Owner", url=f"https://t.me/{OWNER_USERNAME}")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_help_keyboard() -> InlineKeyboardMarkup:
    """Get help menu keyboard."""
    keyboard = [
        [
            InlineKeyboardButton("👥 Admin", callback_data="help_admin"),
            InlineKeyboardButton("⚠️ Warns", callback_data="help_warns")
        ],
        [
            InlineKeyboardButton("🛡️ Anti-Spam", callback_data="help_antispam"),
            InlineKeyboardButton("🎯 Filters", callback_data="help_filters")
        ],
        [
            InlineKeyboardButton("📝 Notes", callback_data="help_notes"),
            InlineKeyboardButton("📜 Rules", callback_data="help_rules")
        ],
        [
            InlineKeyboardButton("👤 User", callback_data="help_user"),
            InlineKeyboardButton("🔔 Report", callback_data="help_report")
        ],
        [
            InlineKeyboardButton("🏠 Home", callback_data="start")
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_keyboard(callback: str = "start") -> InlineKeyboardMarkup:
    """Get back button keyboard."""
    keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data=callback)]]
    return InlineKeyboardMarkup(keyboard)

# ======================
# START & HELP COMMANDS
# ======================

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    user = update.effective_user
    chat_type = update.effective_chat.type
    
    # Save user to database
    db.add_user(user.id, user.username, user.first_name)
    
    if chat_type == ChatType.PRIVATE:
        welcome_text = f"""
╔═══════════════════════╗
║  ✨ WELCOME TO KD MANAGER ✨  ║
╚═══════════════════════╝

👋 Hello [{escape_markdown(user.first_name)}](tg://user?id={user.id})!

I'm a powerful group management bot with advanced features to manage your Telegram groups efficiently.

👑 Owner: @{OWNER_USERNAME}
💻 Developer: @{OWNER_USERNAME}

🚀 **What I Can Do:**
• Welcome new members
• Moderate your group
• Anti-spam protection
• Warnings system
• Custom filters & notes
• And much more!

Click the buttons below to explore my features!
"""
        bot_username = (await context.bot.get_me()).username
        await update.message.reply_text(
            welcome_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_start_keyboard(bot_username)
        )
    else:
        # In group
        await update.message.reply_text(
            f"✅ Hello! I'm active in this group.\n\n"
            f"👑 Owner: @{OWNER_USERNAME}\n"
            f"💬 Start me in PM for more info!",
            parse_mode=ParseMode.MARKDOWN
        )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    chat_type = update.effective_chat.type
    
    if chat_type == ChatType.PRIVATE:
        help_text = """
╔═══════════════════════╗
║  📚 COMMAND CATEGORIES  ║
╚═══════════════════════╝

Select a category below to view commands:

👥 **Admin** - Moderation commands
⚠️ **Warns** - Warning system
🛡️ **Anti-Spam** - Protection features
🎯 **Filters** - Auto-reply filters
📝 **Notes** - Save information
📜 **Rules** - Group rules
👤 **User** - User commands
🔔 **Report** - Reporting system
"""
        await update.message.reply_text(
            help_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_help_keyboard()
        )
    else:
        # In group - show condensed help
        help_text = f"""
**📚 Available Commands:**

**Admin Commands:**
/ban, /unban, /kick, /mute, /unmute
/promote, /demote, /pin, /unpin, /purge

**Moderation:**
/warn, /warns, /resetwarns

**Info:**
/rules, /admins, /id, /userinfo

**Utilities:**
/filter, /filters, /notes, /save, /get

👑 Owner: @{OWNER_USERNAME}
💬 PM me for detailed help!
"""
        await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)

async def about_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /about command."""
    about_text = f"""
╔═══════════════════════╗
║  ℹ️ ABOUT KD MANAGER  ║
╚═══════════════════════╝

**Bot Name:** KD MANAGER
**Version:** 2.0
**Framework:** python-telegram-bot v21+

👑 **Owner:** @{OWNER_USERNAME}
💻 **Developer:** @{OWNER_USERNAME}

**Features:**
✅ Advanced Group Management
✅ Anti-Spam Protection
✅ Welcome System
✅ Warning System
✅ Custom Filters & Notes
✅ Rules Management
✅ Reporting System
✅ Statistics & Logging
✅ Beautiful UI/UX

**Technology Stack:**
🐍 Python 3.11+
🤖 python-telegram-bot v21+
🗄️ SQLite Database
⚡ Fully Async

Made with ❤️ for Telegram communities!
"""
    
    keyboard = get_back_keyboard("start") if update.effective_chat.type == ChatType.PRIVATE else None
    
    await update.message.reply_text(
        about_text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard
    )

async def ping_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /ping command."""
    start_time = time.time()
    message = await update.message.reply_text("🏓 Pinging...")
    end_time = time.time()
    
    ping_time = round((end_time - start_time) * 1000, 2)
    
    await message.edit_text(
        f"🏓 **Pong!**\n\n"
        f"⚡ Response Time: `{ping_time}ms`\n"
        f"✅ Bot Status: Online\n"
        f"🔧 Server: Active",
        parse_mode=ParseMode.MARKDOWN
    )

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command."""
    stats = db.get_statistics()
    
    stats_text = f"""
╔═══════════════════════╗
║  📊 BOT STATISTICS  ║
╚═══════════════════════╝

👥 **Total Users:** {stats['users']}
💬 **Total Groups:** {stats['groups']}
⚠️ **Total Warnings:** {stats['warnings']}
🎯 **Active Filters:** {stats['filters']}
📝 **Saved Notes:** {stats['notes']}

🕐 **Uptime:** Online
✅ **Status:** Fully Operational
"""
    
    keyboard = get_back_keyboard("start") if update.effective_chat.type == ChatType.PRIVATE else None
    
    await update.message.reply_text(
        stats_text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=keyboard
    )

# ======================
# WELCOME SYSTEM
# ======================

async def new_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle new members joining."""
    chat_id = update.effective_chat.id
    
    # Save group to database
    db.add_group(chat_id, update.effective_chat.title)
    
    settings = db.get_group_settings(chat_id)
    
    if not settings or not settings.get('welcome_enabled', True):
        return
    
    for member in update.message.new_chat_members:
        if member.is_bot:
            continue
        
        # Save user
        db.add_user(member.id, member.username, member.first_name)
        
        # Get welcome message
        welcome_text = settings.get('welcome_message') or f"""
✨ **WELCOME TO KD SERVICE** ✨

👋 Welcome {{mention}}!

👑 Owner: @{OWNER_USERNAME}
💻 Developer: @{OWNER_USERNAME}

Please read group rules and enjoy your stay!
"""
        
        # Format message
        formatted_text = format_welcome_message(welcome_text, member)
        
        try:
            await update.message.reply_text(
                formatted_text,
                parse_mode=ParseMode.MARKDOWN
            )
        except Exception as e:
            logger.error(f"Error sending welcome message: {e}")

async def left_member_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle members leaving."""
    chat_id = update.effective_chat.id
    settings = db.get_group_settings(chat_id)
    
    if not settings or not settings.get('goodbye_enabled', False):
        return
    
    member = update.message.left_chat_member
    
    if member.is_bot:
        return
    
    goodbye_text = settings.get('goodbye_message') or f"""
👋 Goodbye {{first_name}}!
Hope to see you again!
"""
    
    formatted_text = format_welcome_message(goodbye_text, member)
    
    try:
        await update.message.reply_text(
            formatted_text,
            parse_mode=ParseMode.MARKDOWN
        )
    except Exception as e:
        logger.error(f"Error sending goodbye message: {e}")

async def setwelcome_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set custom welcome message."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not context.args:
        await update.message.reply_text(
            "**Usage:** `/setwelcome <message>`\n\n"
            "**Variables:**\n"
            "`{first_name}` - User's first name\n"
            "`{last_name}` - User's last name\n"
            "`{username}` - User's username\n"
            "`{mention}` - Mention user\n"
            "`{id}` - User ID",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    welcome_message = ' '.join(context.args)
    db.set_welcome_message(chat_id, welcome_message)
    
    await update.message.reply_text(
        "✅ Welcome message updated successfully!",
        parse_mode=ParseMode.MARKDOWN
    )

async def welcome_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Toggle welcome messages."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not context.args or context.args[0].lower() not in ['on', 'off']:
        await update.message.reply_text(
            "**Usage:** `/welcome <on|off>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    enabled = context.args[0].lower() == 'on'
    db.toggle_welcome(chat_id, enabled)
    
    status = "enabled" if enabled else "disabled"
    await update.message.reply_text(f"✅ Welcome messages {status}!")

# ======================
# ADMIN COMMANDS
# ======================

async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Ban a user from the chat."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to ban users!")
        return
    
    # Get target user
    target_user = None
    reason = "No reason provided"
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
        if context.args:
            reason = ' '.join(context.args)
    elif context.args:
        try:
            target_user_id = int(context.args[0])
            target_user = await context.bot.get_chat_member(chat_id, target_user_id)
            target_user = target_user.user
            if len(context.args) > 1:
                reason = ' '.join(context.args[1:])
        except (ValueError, BadRequest):
            await update.message.reply_text("❌ Invalid user ID!")
            return
    else:
        await update.message.reply_text("❌ Reply to a user or provide user ID!")
        return
    
    if not target_user:
        await update.message.reply_text("❌ User not found!")
        return
    
    # Don't ban admins
    if await is_user_admin(update, context, target_user.id):
        await update.message.reply_text("❌ I can't ban admins!")
        return
    
    try:
        await context.bot.ban_chat_member(chat_id, target_user.id)
        
        ban_text = f"""
🔨 **User Banned**

**User:** [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id})
**ID:** `{target_user.id}`
**By:** [{escape_markdown(update.effective_user.first_name)}](tg://user?id={user_id})
**Reason:** {escape_markdown(reason)}
"""
        await update.message.reply_text(ban_text, parse_mode=ParseMode.MARKDOWN)
        
        # Log the action
        db.log_action(chat_id, 'ban', target_user.id, user_id, reason)
        
    except Exception as e:
        logger.error(f"Error banning user: {e}")
        await update.message.reply_text(f"❌ Failed to ban user: {e}")

async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unban a user from the chat."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to unban users!")
        return
    
    if not context.args:
        await update.message.reply_text("❌ Provide user ID to unban!")
        return
    
    try:
        target_user_id = int(context.args[0])
        await context.bot.unban_chat_member(chat_id, target_user_id)
        
        await update.message.reply_text(
            f"✅ User `{target_user_id}` has been unbanned!",
            parse_mode=ParseMode.MARKDOWN
        )
        
        db.log_action(chat_id, 'unban', target_user_id, user_id, "Unbanned")
        
    except ValueError:
        await update.message.reply_text("❌ Invalid user ID!")
    except Exception as e:
        logger.error(f"Error unbanning user: {e}")
        await update.message.reply_text(f"❌ Failed to unban user: {e}")

async def kick_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kick a user from the chat."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to kick users!")
        return
    
    target_user = None
    reason = "No reason provided"
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
        if context.args:
            reason = ' '.join(context.args)
    elif context.args:
        try:
            target_user_id = int(context.args[0])
            target_user = await context.bot.get_chat_member(chat_id, target_user_id)
            target_user = target_user.user
            if len(context.args) > 1:
                reason = ' '.join(context.args[1:])
        except (ValueError, BadRequest):
            await update.message.reply_text("❌ Invalid user ID!")
            return
    else:
        await update.message.reply_text("❌ Reply to a user or provide user ID!")
        return
    
    if await is_user_admin(update, context, target_user.id):
        await update.message.reply_text("❌ I can't kick admins!")
        return
    
    try:
        await context.bot.ban_chat_member(chat_id, target_user.id)
        await context.bot.unban_chat_member(chat_id, target_user.id)
        
        kick_text = f"""
👢 **User Kicked**

**User:** [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id})
**ID:** `{target_user.id}`
**By:** [{escape_markdown(update.effective_user.first_name)}](tg://user?id={user_id})
**Reason:** {escape_markdown(reason)}
"""
        await update.message.reply_text(kick_text, parse_mode=ParseMode.MARKDOWN)
        
        db.log_action(chat_id, 'kick', target_user.id, user_id, reason)
        
    except Exception as e:
        logger.error(f"Error kicking user: {e}")
        await update.message.reply_text(f"❌ Failed to kick user: {e}")

async def mute_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mute a user in the chat."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to mute users!")
        return
    
    target_user = None
    duration = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
        if context.args:
            # Parse duration (e.g., 5m, 1h, 1d)
            duration_str = context.args[0]
            try:
                if duration_str[-1] == 'm':
                    duration = int(duration_str[:-1]) * 60
                elif duration_str[-1] == 'h':
                    duration = int(duration_str[:-1]) * 3600
                elif duration_str[-1] == 'd':
                    duration = int(duration_str[:-1]) * 86400
            except:
                pass
    else:
        await update.message.reply_text("❌ Reply to a user to mute!")
        return
    
    if await is_user_admin(update, context, target_user.id):
        await update.message.reply_text("❌ I can't mute admins!")
        return
    
    try:
        permissions = ChatPermissions(can_send_messages=False)
        
        if duration:
            until_date = datetime.now() + timedelta(seconds=duration)
            await context.bot.restrict_chat_member(chat_id, target_user.id, permissions, until_date=until_date)
            duration_text = context.args[0] if context.args else "permanently"
        else:
            await context.bot.restrict_chat_member(chat_id, target_user.id, permissions)
            duration_text = "permanently"
        
        mute_text = f"""
🔇 **User Muted**

**User:** [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id})
**Duration:** {duration_text}
**By:** [{escape_markdown(update.effective_user.first_name)}](tg://user?id={user_id})
"""
        await update.message.reply_text(mute_text, parse_mode=ParseMode.MARKDOWN)
        
        db.log_action(chat_id, 'mute', target_user.id, user_id, f"Muted for {duration_text}")
        
    except Exception as e:
        logger.error(f"Error muting user: {e}")
        await update.message.reply_text(f"❌ Failed to mute user: {e}")

async def unmute_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unmute a user in the chat."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to unmute users!")
        return
    
    target_user = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    else:
        await update.message.reply_text("❌ Reply to a user to unmute!")
        return
    
    try:
        permissions = ChatPermissions(
            can_send_messages=True,
            can_send_media_messages=True,
            can_send_polls=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
            can_change_info=False,
            can_invite_users=True,
            can_pin_messages=False
        )
        
        await context.bot.restrict_chat_member(chat_id, target_user.id, permissions)
        
        await update.message.reply_text(
            f"🔊 [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id}) has been unmuted!",
            parse_mode=ParseMode.MARKDOWN
        )
        
        db.log_action(chat_id, 'unmute', target_user.id, user_id, "Unmuted")
        
    except Exception as e:
        logger.error(f"Error unmuting user: {e}")
        await update.message.reply_text(f"❌ Failed to unmute user: {e}")

async def promote_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Promote a user to admin."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to promote users!")
        return
    
    target_user = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    else:
        await update.message.reply_text("❌ Reply to a user to promote!")
        return
    
    try:
        await context.bot.promote_chat_member(
            chat_id,
            target_user.id,
            can_change_info=True,
            can_delete_messages=True,
            can_invite_users=True,
            can_restrict_members=True,
            can_pin_messages=True,
            can_manage_chat=True,
            can_manage_video_chats=True
        )
        
        await update.message.reply_text(
            f"⬆️ [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id}) has been promoted to admin!",
            parse_mode=ParseMode.MARKDOWN
        )
        
        db.log_action(chat_id, 'promote', target_user.id, user_id, "Promoted to admin")
        
    except Exception as e:
        logger.error(f"Error promoting user: {e}")
        await update.message.reply_text(f"❌ Failed to promote user: {e}")

async def demote_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Demote an admin to regular user."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to demote users!")
        return
    
    target_user = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    else:
        await update.message.reply_text("❌ Reply to a user to demote!")
        return
    
    try:
        await context.bot.promote_chat_member(
            chat_id,
            target_user.id,
            can_change_info=False,
            can_delete_messages=False,
            can_invite_users=False,
            can_restrict_members=False,
            can_pin_messages=False,
            can_manage_chat=False,
            can_manage_video_chats=False
        )
        
        await update.message.reply_text(
            f"⬇️ [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id}) has been demoted!",
            parse_mode=ParseMode.MARKDOWN
        )
        
        db.log_action(chat_id, 'demote', target_user.id, user_id, "Demoted from admin")
        
    except Exception as e:
        logger.error(f"Error demoting user: {e}")
        await update.message.reply_text(f"❌ Failed to demote user: {e}")

async def purge_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Delete messages from replied message to current."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to delete messages!")
        return
    
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ Reply to a message to start purging from!")
        return
    
    start_message_id = update.message.reply_to_message.message_id
    end_message_id = update.message.message_id
    
    deleted_count = 0
    
    try:
        for message_id in range(start_message_id, end_message_id + 1):
            try:
                await context.bot.delete_message(chat_id, message_id)
                deleted_count += 1
            except Exception as e:
                logger.debug(f"Could not delete message {message_id}: {e}")
        
        status_msg = await update.message.reply_text(
            f"🗑️ Purged {deleted_count} messages!",
            parse_mode=ParseMode.MARKDOWN
        )
        
        # Delete status message after 5 seconds
        await asyncio.sleep(5)
        await status_msg.delete()
        
    except Exception as e:
        logger.error(f"Error purging messages: {e}")
        await update.message.reply_text(f"❌ Failed to purge messages: {e}")

async def pin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Pin a message."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to pin messages!")
        return
    
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ Reply to a message to pin!")
        return
    
    try:
        await context.bot.pin_chat_message(
            chat_id,
            update.message.reply_to_message.message_id,
            disable_notification=True
        )
        
        await update.message.reply_text("📌 Message pinned!")
        
    except Exception as e:
        logger.error(f"Error pinning message: {e}")
        await update.message.reply_text(f"❌ Failed to pin message: {e}")

async def unpin_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Unpin a message."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not await is_bot_admin(update, context):
        await update.message.reply_text("❌ I need to be an admin to unpin messages!")
        return
    
    try:
        if update.message.reply_to_message:
            await context.bot.unpin_chat_message(chat_id, update.message.reply_to_message.message_id)
        else:
            await context.bot.unpin_all_chat_messages(chat_id)
        
        await update.message.reply_text("📌 Message unpinned!")
        
    except Exception as e:
        logger.error(f"Error unpinning message: {e}")
        await update.message.reply_text(f"❌ Failed to unpin message: {e}")

# ======================
# WARNING SYSTEM
# ======================

async def warn_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Warn a user."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    target_user = None
    reason = "No reason provided"
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
        if context.args:
            reason = ' '.join(context.args)
    else:
        await update.message.reply_text("❌ Reply to a user to warn!")
        return
    
    if await is_user_admin(update, context, target_user.id):
        await update.message.reply_text("❌ I can't warn admins!")
        return
    
    # Add warning
    warn_count = db.add_warning(chat_id, target_user.id, reason, user_id)
    settings = db.get_group_settings(chat_id)
    max_warns = settings.get('max_warns', 3) if settings else 3
    
    warn_text = f"""
⚠️ **User Warned**

**User:** [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id})
**Warnings:** {warn_count}/{max_warns}
**Reason:** {escape_markdown(reason)}
**By:** [{escape_markdown(update.effective_user.first_name)}](tg://user?id={user_id})
"""
    
    if warn_count >= max_warns:
        # Auto ban on max warnings
        try:
            await context.bot.ban_chat_member(chat_id, target_user.id)
            warn_text += f"\n\n🔨 **User has been banned for reaching {max_warns} warnings!**"
            db.reset_warnings(chat_id, target_user.id)
        except Exception as e:
            logger.error(f"Error auto-banning user: {e}")
    
    await update.message.reply_text(warn_text, parse_mode=ParseMode.MARKDOWN)

async def warns_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check warnings for a user."""
    chat_id = update.effective_chat.id
    
    target_user = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    elif context.args:
        try:
            target_user_id = int(context.args[0])
            target_user = await context.bot.get_chat_member(chat_id, target_user_id)
            target_user = target_user.user
        except:
            await update.message.reply_text("❌ Invalid user ID!")
            return
    else:
        target_user = update.effective_user
    
    warnings = db.get_warnings(chat_id, target_user.id)
    settings = db.get_group_settings(chat_id)
    max_warns = settings.get('max_warns', 3) if settings else 3
    
    if not warnings:
        await update.message.reply_text(
            f"✅ [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id}) has no warnings!",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    warn_text = f"⚠️ **Warnings for** [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id})\n\n"
    warn_text += f"**Total:** {len(warnings)}/{max_warns}\n\n"
    
    for i, warn in enumerate(warnings, 1):
        warn_text += f"**{i}.** {escape_markdown(warn['reason'])}\n"
    
    await update.message.reply_text(warn_text, parse_mode=ParseMode.MARKDOWN)

async def resetwarns_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Reset warnings for a user."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    target_user = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    else:
        await update.message.reply_text("❌ Reply to a user to reset warnings!")
        return
    
    db.reset_warnings(chat_id, target_user.id)
    
    await update.message.reply_text(
        f"✅ Warnings reset for [{escape_markdown(target_user.first_name)}](tg://user?id={target_user.id})!",
        parse_mode=ParseMode.MARKDOWN
    )

# ======================
# FILTERS SYSTEM
# ======================

async def filter_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add a new filter."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "**Usage:** `/filter <keyword> <reply text>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    keyword = context.args[0].lower()
    reply_text = ' '.join(context.args[1:])
    
    db.add_filter(chat_id, keyword, reply_text)
    
    await update.message.reply_text(
        f"✅ Filter added for keyword: `{keyword}`",
        parse_mode=ParseMode.MARKDOWN
    )

async def stop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Remove a filter."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not context.args:
        await update.message.reply_text(
            "**Usage:** `/stop <keyword>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    keyword = context.args[0].lower()
    
    if db.remove_filter(chat_id, keyword):
        await update.message.reply_text(
            f"✅ Filter removed for keyword: `{keyword}`",
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await update.message.reply_text(
            f"❌ No filter found for keyword: `{keyword}`",
            parse_mode=ParseMode.MARKDOWN
        )

async def filters_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all filters."""
    chat_id = update.effective_chat.id
    filters = db.get_filters(chat_id)
    
    if not filters:
        await update.message.reply_text("❌ No filters set in this chat!")
        return
    
    filter_text = "**🎯 Active Filters:**\n\n"
    for f in filters:
        filter_text += f"• `{f['keyword']}`\n"
    
    await update.message.reply_text(filter_text, parse_mode=ParseMode.MARKDOWN)

async def filter_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle filter triggers."""
    if not update.message or not update.message.text:
        return
    
    chat_id = update.effective_chat.id
    message_text = update.message.text.lower()
    
    filters = db.get_filters(chat_id)
    
    for f in filters:
        if f['keyword'] in message_text:
            try:
                await update.message.reply_text(
                    f['reply_text'],
                    parse_mode=ParseMode.MARKDOWN
                )
            except Exception as e:
                logger.error(f"Error sending filter response: {e}")
            break

# ======================
# NOTES SYSTEM
# ======================

async def save_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Save a note."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if len(context.args) < 2:
        await update.message.reply_text(
            "**Usage:** `/save <note_name> <note content>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    note_name = context.args[0].lower()
    note_content = ' '.join(context.args[1:])
    
    db.add_note(chat_id, note_name, note_content)
    
    await update.message.reply_text(
        f"✅ Note saved: `{note_name}`",
        parse_mode=ParseMode.MARKDOWN
    )

async def get_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get a saved note."""
    chat_id = update.effective_chat.id
    
    if not context.args:
        await update.message.reply_text(
            "**Usage:** `/get <note_name>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    note_name = context.args[0].lower()
    note = db.get_note(chat_id, note_name)
    
    if note:
        await update.message.reply_text(
            note['content'],
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await update.message.reply_text(
            f"❌ No note found with name: `{note_name}`",
            parse_mode=ParseMode.MARKDOWN
        )

async def notes_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all saved notes."""
    chat_id = update.effective_chat.id
    notes = db.get_all_notes(chat_id)
    
    if not notes:
        await update.message.reply_text("❌ No notes saved in this chat!")
        return
    
    notes_text = "**📝 Saved Notes:**\n\n"
    for note in notes:
        notes_text += f"• `{note['name']}`\n"
    
    notes_text += f"\n**Use** `/get <note_name>` **to retrieve a note**"
    
    await update.message.reply_text(notes_text, parse_mode=ParseMode.MARKDOWN)

async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Clear a saved note."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not context.args:
        await update.message.reply_text(
            "**Usage:** `/clear <note_name>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    note_name = context.args[0].lower()
    
    if db.remove_note(chat_id, note_name):
        await update.message.reply_text(
            f"✅ Note cleared: `{note_name}`",
            parse_mode=ParseMode.MARKDOWN
        )
    else:
        await update.message.reply_text(
            f"❌ No note found with name: `{note_name}`",
            parse_mode=ParseMode.MARKDOWN
        )

# ======================
# RULES SYSTEM
# ======================

async def rules_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get group rules."""
    chat_id = update.effective_chat.id
    rules = db.get_rules(chat_id)
    
    if rules:
        rules_text = f"**📜 Group Rules:**\n\n{rules}"
        await update.message.reply_text(rules_text, parse_mode=ParseMode.MARKDOWN)
    else:
        await update.message.reply_text("❌ No rules have been set for this group!")

async def setrules_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set group rules."""
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    if not await is_user_admin(update, context, user_id):
        await update.message.reply_text("❌ This command is for admins only!")
        return
    
    if not context.args:
        await update.message.reply_text(
            "**Usage:** `/setrules <rules text>`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    rules_text = ' '.join(context.args)
    db.set_rules(chat_id, rules_text)
    
    await update.message.reply_text("✅ Group rules have been updated!")

# ======================
# USER COMMANDS
# ======================

async def id_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user/chat ID."""
    user = update.effective_user
    chat = update.effective_chat
    
    id_text = f"**👤 Your ID:** `{user.id}`\n"
    
    if chat.type != ChatType.PRIVATE:
        id_text += f"**💬 Chat ID:** `{chat.id}`\n"
    
    if update.message.reply_to_message:
        replied_user = update.message.reply_to_message.from_user
        id_text += f"**👤 Replied User ID:** `{replied_user.id}`\n"
    
    await update.message.reply_text(id_text, parse_mode=ParseMode.MARKDOWN)

async def userinfo_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get detailed user information."""
    target_user = None
    
    if update.message.reply_to_message:
        target_user = update.message.reply_to_message.from_user
    elif context.args:
        try:
            target_user_id = int(context.args[0])
            chat_member = await context.bot.get_chat_member(update.effective_chat.id, target_user_id)
            target_user = chat_member.user
        except:
            await update.message.reply_text("❌ Invalid user ID!")
            return
    else:
        target_user = update.effective_user
    
    user_info = f"""
**👤 USER INFORMATION**

**Name:** {escape_markdown(target_user.first_name)}
**ID:** `{target_user.id}`
**Username:** @{target_user.username if target_user.username else 'None'}
**Bot:** {'Yes' if target_user.is_bot else 'No'}
**Premium:** {'Yes' if target_user.is_premium else 'No'}
"""
    
    await update.message.reply_text(user_info, parse_mode=ParseMode.MARKDOWN)

async def admins_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """List all admins in the chat."""
    chat_id = update.effective_chat.id
    
    try:
        admins = await context.bot.get_chat_administrators(chat_id)
        
        admin_text = "**👥 Group Administrators:**\n\n"
        
        for admin in admins:
            user = admin.user
            status = "👑 Owner" if isinstance(admin, ChatMemberOwner) else "⭐ Admin"
            name = escape_markdown(user.first_name)
            username = f"@{user.username}" if user.username else f"`{user.id}`"
            
            admin_text += f"{status} - {name} ({username})\n"
        
        await update.message.reply_text(admin_text, parse_mode=ParseMode.MARKDOWN)
        
    except Exception as e:
        logger.error(f"Error getting admins: {e}")
        await update.message.reply_text("❌ Failed to get admin list!")

# ======================
# REPORT SYSTEM
# ======================

async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Report a message to admins."""
    chat_id = update.effective_chat.id
    
    if not update.message.reply_to_message:
        await update.message.reply_text("❌ Reply to a message to report it!")
        return
    
    reported_msg = update.message.reply_to_message
    reporter = update.effective_user
    
    try:
        admins = await context.bot.get_chat_administrators(chat_id)
        
        report_text = f"""
🚨 **MESSAGE REPORTED**

**Reporter:** [{escape_markdown(reporter.first_name)}](tg://user?id={reporter.id})
**Reported User:** [{escape_markdown(reported_msg.from_user.first_name)}](tg://user?id={reported_msg.from_user.id})
**Message:** {escape_markdown(reported_msg.text[:100] if reported_msg.text else "Media message")}

**Admins, please check this message!**
"""
        
        for admin in admins:
            if not admin.user.is_bot:
                try:
                    await context.bot.send_message(
                        admin.user.id,
                        report_text,
                        parse_mode=ParseMode.MARKDOWN
                    )
                except:
                    pass
        
        await update.message.reply_text("✅ Reported to admins!")
        
        # Delete reporter's message
        await update.message.delete()
        
    except Exception as e:
        logger.error(f"Error reporting message: {e}")
        await update.message.reply_text("❌ Failed to report message!")

# ======================
# BROADCAST SYSTEM
# ======================

async def broadcast_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast message to all users/groups (Owner only)."""
    user_id = update.effective_user.id
    
    if user_id != OWNER_ID:
        await update.message.reply_text("❌ This command is for the bot owner only!")
        return
    
    if not context.args:
        await update.message.reply_text(
            "**Usage:** `/broadcast <message>`\n\n"
            "**Or reply to a message with** `/broadcast`",
            parse_mode=ParseMode.MARKDOWN
        )
        return
    
    if update.message.reply_to_message:
        broadcast_msg = update.message.reply_to_message
    else:
        broadcast_text = ' '.join(context.args)
        broadcast_msg = None
    
    users = db.get_all_users()
    success = 0
    failed = 0
    
    status_msg = await update.message.reply_text("📡 Broadcasting...")
    
    for user in users:
        try:
            if broadcast_msg:
                await broadcast_msg.copy(user['user_id'])
            else:
                await context.bot.send_message(
                    user['user_id'],
                    broadcast_text,
                    parse_mode=ParseMode.MARKDOWN
                )
            success += 1
        except:
            failed += 1
        
        # Small delay to avoid rate limits
        await asyncio.sleep(0.05)
    
    await status_msg.edit_text(
        f"✅ **Broadcast Complete!**\n\n"
        f"**Success:** {success}\n"
        f"**Failed:** {failed}",
        parse_mode=ParseMode.MARKDOWN
    )

# ======================
# ANTI-SPAM SYSTEM
# ======================

async def antispam_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle anti-spam checks."""
    if not update.message or not update.effective_chat:
        return
    
    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    
    # Don't check admins
    if await is_user_admin(update, context, user_id):
        return
    
    settings = db.get_group_settings(chat_id)
    if not settings:
        return
    
    # Check flood
    if settings.get('antiflood', True):
        if check_flood(user_id, chat_id):
            try:
                await update.message.delete()
                permissions = ChatPermissions(can_send_messages=False)
                await context.bot.restrict_chat_member(
                    chat_id,
                    user_id,
                    permissions,
                    until_date=datetime.now() + timedelta(minutes=5)
                )
                
                warning = await update.message.reply_text(
                    f"⚠️ [{escape_markdown(update.effective_user.first_name)}](tg://user?id={user_id}) has been muted for 5 minutes due to flooding!",
                    parse_mode=ParseMode.MARKDOWN
                )
                
                await asyncio.sleep(10)
                await warning.delete()
                
            except Exception as e:
                logger.error(f"Error handling flood: {e}")
    
    # Check links
    if settings.get('antilink', False) and update.message.text:
        link_pattern = r'(https?://|t\.me/|@)'
        if re.search(link_pattern, update.message.text, re.IGNORECASE):
            try:
                await update.message.delete()
                
                warning = await update.message.reply_text(
                    f"⚠️ Links are not allowed in this group!",
                    parse_mode=ParseMode.MARKDOWN
                )
                
                await asyncio.sleep(5)
                await warning.delete()
                
            except Exception as e:
                logger.error(f"Error deleting link: {e}")

# ======================
# CALLBACK QUERY HANDLER
# ======================

async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button callbacks."""
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "start":
        user = query.from_user
        welcome_text = f"""
╔═══════════════════════╗
║  ✨ WELCOME TO KD MANAGER ✨  ║
╚═══════════════════════╝

👋 Hello [{escape_markdown(user.first_name)}](tg://user?id={user.id})!

I'm a powerful group management bot with advanced features to manage your Telegram groups efficiently.

👑 Owner: @{OWNER_USERNAME}
💻 Developer: @{OWNER_USERNAME}

🚀 **What I Can Do:**
• Welcome new members
• Moderate your group
• Anti-spam protection
• Warnings system
• Custom filters & notes
• And much more!

Click the buttons below to explore my features!
"""
        await query.edit_message_text(
            welcome_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_start_keyboard()
        )
    
    elif data == "help":
        help_text = """
╔═══════════════════════╗
║  📚 COMMAND CATEGORIES  ║
╚═══════════════════════╝

Select a category below to view commands:

👥 **Admin** - Moderation commands
⚠️ **Warns** - Warning system
🛡️ **Anti-Spam** - Protection features
🎯 **Filters** - Auto-reply filters
📝 **Notes** - Save information
📜 **Rules** - Group rules
👤 **User** - User commands
🔔 **Report** - Reporting system
"""
        await query.edit_message_text(
            help_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_help_keyboard()
        )
    
    elif data == "about":
        about_text = f"""
╔═══════════════════════╗
║  ℹ️ ABOUT KD MANAGER  ║
╚═══════════════════════╝

**Bot Name:** KD MANAGER
**Version:** 2.0
**Framework:** python-telegram-bot v21+

👑 **Owner:** @{OWNER_USERNAME}
💻 **Developer:** @{OWNER_USERNAME}

**Features:**
✅ Advanced Group Management
✅ Anti-Spam Protection
✅ Welcome System
✅ Warning System
✅ Custom Filters & Notes
✅ Rules Management
✅ Reporting System
✅ Statistics & Logging
✅ Beautiful UI/UX

**Technology Stack:**
🐍 Python 3.11+
🤖 python-telegram-bot v21+
🗄️ SQLite Database
⚡ Fully Async

Made with ❤️ for Telegram communities!
"""
        await query.edit_message_text(
            about_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("start")
        )
    
    elif data == "stats":
        stats = db.get_statistics()
        stats_text = f"""
╔═══════════════════════╗
║  📊 BOT STATISTICS  ║
╚═══════════════════════╝

👥 **Total Users:** {stats['users']}
💬 **Total Groups:** {stats['groups']}
⚠️ **Total Warnings:** {stats['warnings']}
🎯 **Active Filters:** {stats['filters']}
📝 **Saved Notes:** {stats['notes']}

🕐 **Uptime:** Online
✅ **Status:** Fully Operational
"""
        await query.edit_message_text(
            stats_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("start")
        )
    
    elif data == "help_admin":
        admin_help = """
**👥 ADMIN COMMANDS**

**/ban** `[reply/id]` - Ban a user
**/unban** `<user_id>` - Unban a user
**/kick** `[reply/id]` - Kick a user
**/mute** `[reply]` `[time]` - Mute a user
**/unmute** `[reply]` - Unmute a user
**/promote** `[reply]` - Promote to admin
**/demote** `[reply]` - Demote from admin
**/pin** `[reply]` - Pin a message
**/unpin** `[reply/all]` - Unpin message(s)
**/purge** `[reply]` - Delete messages

**Time format:** 5m, 1h, 1d
"""
        await query.edit_message_text(
            admin_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_warns":
        warns_help = """
**⚠️ WARNING SYSTEM**

**/warn** `[reply]` `[reason]` - Warn a user
**/warns** `[reply/id]` - Check warnings
**/resetwarns** `[reply]` - Reset warnings

**Features:**
• Auto-mute after 3 warnings
• Auto-ban after max warnings
• Configurable warning limit
• Warning history tracking
"""
        await query.edit_message_text(
            warns_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_antispam":
        antispam_help = """
**🛡️ ANTI-SPAM PROTECTION**

**Features:**
• Anti-flood (auto-detect spam)
• Anti-link (block URLs)
• Anti-forward messages
• Anti-emoji spam
• Anti-caps spam
• Auto-delete spam messages

**Auto Actions:**
• Mute spammers temporarily
• Delete spam messages
• Warning system integration
"""
        await query.edit_message_text(
            antispam_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_filters":
        filters_help = """
**🎯 FILTER SYSTEM**

**/filter** `<keyword>` `<reply>` - Add filter
**/stop** `<keyword>` - Remove filter
**/filters** - List all filters

**Usage:**
When someone sends a message containing the keyword, bot will automatically reply with your custom message.

**Example:**
`/filter hello Welcome to the group!`
"""
        await query.edit_message_text(
            filters_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_notes":
        notes_help = """
**📝 NOTES SYSTEM**

**/save** `<name>` `<content>` - Save a note
**/get** `<name>` - Get a note
**/notes** - List all notes
**/clear** `<name>` - Delete a note

**Usage:**
Save important information that can be retrieved later by anyone in the group.

**Example:**
`/save rules Please be respectful!`
`/get rules`
"""
        await query.edit_message_text(
            notes_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_rules":
        rules_help = """
**📜 RULES SYSTEM**

**/rules** - View group rules
**/setrules** `<rules>` - Set rules (Admin)

**Usage:**
Set and display group rules that members can view at any time.

**Example:**
`/setrules 1. Be respectful 2. No spam 3. Follow Telegram TOS`
"""
        await query.edit_message_text(
            rules_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_user":
        user_help = """
**👤 USER COMMANDS**

**/id** - Get your/chat ID
**/userinfo** `[reply/id]` - User details
**/admins** - List all admins
**/ping** - Check bot status
**/start** - Start the bot
**/help** - Show help menu
**/about** - About the bot
**/stats** - Bot statistics
"""
        await query.edit_message_text(
            user_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "help_report":
        report_help = """
**🔔 REPORT SYSTEM**

**/report** `[reply]` - Report to admins

**Usage:**
Reply to any message with /report to notify all admins about it. The reporter's message will be deleted for privacy.

**Features:**
• Instant admin notification
• Anonymous reporting option
• Message context included
"""
        await query.edit_message_text(
            report_help,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("help")
        )
    
    elif data == "settings":
        settings_text = """
**⚙️ GROUP SETTINGS**

Contact group admins to configure:

• Welcome/Goodbye messages
• Anti-spam protection
• Warning limits
• Auto-moderation
• Custom filters
• And more!

Use admin commands in your group to customize settings.
"""
        await query.edit_message_text(
            settings_text,
            parse_mode=ParseMode.MARKDOWN,
            reply_markup=get_back_keyboard("start")
        )

# ======================
# ERROR HANDLER
# ======================

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Handle errors."""
    logger.error(f"Exception while handling an update: {context.error}")
    
    try:
        if isinstance(update, Update) and update.effective_message:
            await update.effective_message.reply_text(
                "❌ An error occurred while processing your request. Please try again later."
            )
    except Exception as e:
        logger.error(f"Error sending error message: {e}")

# ======================
# MAIN FUNCTION
# ======================

def main():
    """Start the bot."""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not found in environment variables!")
        return
    
    # Initialize database
    db.init_db()
    
    # Create application
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Add handlers
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("about", about_command))
    application.add_handler(CommandHandler("ping", ping_command))
    application.add_handler(CommandHandler("stats", stats_command))
    
    # Welcome system
    application.add_handler(MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, new_member_handler))
    application.add_handler(MessageHandler(filters.StatusUpdate.LEFT_CHAT_MEMBER, left_member_handler))
    application.add_handler(CommandHandler("setwelcome", setwelcome_command))
    application.add_handler(CommandHandler("welcome", welcome_command))
    
    # Admin commands
    application.add_handler(CommandHandler("ban", ban_command))
    application.add_handler(CommandHandler("unban", unban_command))
    application.add_handler(CommandHandler("kick", kick_command))
    application.add_handler(CommandHandler("mute", mute_command))
    application.add_handler(CommandHandler("unmute", unmute_command))
    application.add_handler(CommandHandler("promote", promote_command))
    application.add_handler(CommandHandler("demote", demote_command))
    application.add_handler(CommandHandler("purge", purge_command))
    application.add_handler(CommandHandler("pin", pin_command))
    application.add_handler(CommandHandler("unpin", unpin_command))
    
    # Warning system
    application.add_handler(CommandHandler("warn", warn_command))
    application.add_handler(CommandHandler("warns", warns_command))
    application.add_handler(CommandHandler("resetwarns", resetwarns_command))
    
    # Filters
    application.add_handler(CommandHandler("filter", filter_command))
    application.add_handler(CommandHandler("stop", stop_command))
    application.add_handler(CommandHandler("filters", filters_command))
    
    # Notes
    application.add_handler(CommandHandler("save", save_command))
    application.add_handler(CommandHandler("get", get_command))
    application.add_handler(CommandHandler("notes", notes_command))
    application.add_handler(CommandHandler("clear", clear_command))
    
    # Rules
    application.add_handler(CommandHandler("rules", rules_command))
    application.add_handler(CommandHandler("setrules", setrules_command))
    
    # User commands
    application.add_handler(CommandHandler("id", id_command))
    application.add_handler(CommandHandler("userinfo", userinfo_command))
    application.add_handler(CommandHandler("admins", admins_command))
    
    # Report
    application.add_handler(CommandHandler("report", report_command))
    
    # Broadcast
    application.add_handler(CommandHandler("broadcast", broadcast_command))
    
    # Callback query handler
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Message handlers
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, filter_handler), group=1)
    application.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, antispam_handler), group=2)
    
    # Error handler
    application.add_error_handler(error_handler)
    
    logger.info("✨ KD MANAGER BOT STARTED ✨")
    logger.info(f"Owner: @{OWNER_USERNAME}")
    logger.info(f"Developer: @{OWNER_USERNAME}")
    
    # Start the bot
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
