# 🤖 KD MANAGER BOT

**Professional Telegram Group Management Bot**

![Version](https://img.shields.io/badge/version-2.0-blue)
![Python](https://img.shields.io/badge/python-3.11+-green)
![License](https://img.shields.io/badge/license-MIT-orange)

---

## 👑 Bot Information

- **Bot Name:** KD MANAGER
- **Owner:** @KD853
- **Developer:** @KD853
- **Version:** 2.0
- **Framework:** python-telegram-bot v21+

---

## ✨ Features

### 🎯 Core Features
- ✅ **Fully Asynchronous** - Built with async/await for optimal performance
- ✅ **Modular Structure** - Clean and maintainable codebase
- ✅ **SQLite Database** - Persistent data storage
- ✅ **Beautiful UI** - Colorful inline keyboards for private chat
- ✅ **Production Ready** - Error handling, logging, and rate limiting

### 🛡️ Group Management
- **Welcome System** - Customizable welcome/goodbye messages with variable support
- **Admin Tools** - Ban, kick, mute, promote, demote, purge, pin/unpin
- **Warning System** - Configurable warnings with auto-mute/ban
- **Anti-Spam** - Flood protection, anti-link, anti-forward
- **Filters** - Auto-reply to keywords
- **Notes** - Save and retrieve information
- **Rules** - Set and display group rules
- **Reporting** - Users can report messages to admins

### 📊 Additional Features
- **Statistics Dashboard** - Track users, groups, warnings, filters, notes
- **Broadcast System** - Owner can broadcast to all users
- **Logging System** - Track all admin actions
- **User Info** - Get detailed user information
- **Admin List** - View all group administrators
- **Ping Command** - Check bot status and response time

---

## 📋 Requirements

- Python 3.11 or higher
- pip (Python package manager)
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))

---

## 🚀 Installation

### 📱 Option 1: Termux (Android)

```bash
# Update packages
pkg update && pkg upgrade -y

# Install Python
pkg install python -y

# Install Git
pkg install git -y

# Clone or create project directory
mkdir kd-manager-bot
cd kd-manager-bot

# Create bot files (copy bot.py, database.py, requirements.txt to this directory)

# Install dependencies
pip install -r requirements.txt

# Set your bot token
export BOT_TOKEN="YOUR_BOT_TOKEN_HERE"

# Run the bot
python bot.py
```

#### Keep Bot Running in Termux:
```bash
# Using nohup
nohup python bot.py &

# Or using screen (install first: pkg install screen)
screen -S kdbot
python bot.py
# Press Ctrl+A then D to detach
# To reattach: screen -r kdbot
```

---

### 🖥️ Option 2: Linux VPS

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.11+ (if not installed)
sudo apt install python3 python3-pip -y

# Install Git
sudo apt install git -y

# Create project directory
mkdir /opt/kd-manager-bot
cd /opt/kd-manager-bot

# Create bot files (upload bot.py, database.py, requirements.txt)

# Install dependencies
pip3 install -r requirements.txt

# Set environment variable
export BOT_TOKEN="YOUR_BOT_TOKEN_HERE"

# Run the bot
python3 bot.py
```

#### Run as Systemd Service (Recommended for VPS):

Create service file:
```bash
sudo nano /etc/systemd/system/kdbot.service
```

Add this content:
```ini
[Unit]
Description=KD Manager Telegram Bot
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/opt/kd-manager-bot
Environment="BOT_TOKEN=YOUR_BOT_TOKEN_HERE"
ExecStart=/usr/bin/python3 /opt/kd-manager-bot/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start the service:
```bash
sudo systemctl daemon-reload
sudo systemctl enable kdbot
sudo systemctl start kdbot
sudo systemctl status kdbot
```

Service management commands:
```bash
# View logs
sudo journalctl -u kdbot -f

# Stop bot
sudo systemctl stop kdbot

# Restart bot
sudo systemctl restart kdbot

# Check status
sudo systemctl status kdbot
```

---

### 🪟 Option 3: Windows

```cmd
# Install Python 3.11+ from python.org
# Download and extract bot files to a folder

# Open Command Prompt in bot folder
cd C:\path\to\kd-manager-bot

# Install dependencies
pip install -r requirements.txt

# Set environment variable (CMD)
set BOT_TOKEN=YOUR_BOT_TOKEN_HERE

# Or PowerShell
$env:BOT_TOKEN="YOUR_BOT_TOKEN_HERE"

# Run the bot
python bot.py
```

#### Keep Running (Windows):
- Use Task Scheduler to run on startup
- Or use `pythonw.exe bot.py` to run in background

---

## 🔧 Configuration

### Getting Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/BotFather)
2. Send `/newbot` command
3. Follow instructions to create your bot
4. Copy the bot token provided
5. Set it as environment variable:
   ```bash
   export BOT_TOKEN="123456789:ABCdefGHIjklMNOpqrsTUVwxyz"
   ```

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `BOT_TOKEN` | Your Telegram bot token from BotFather | Yes |

### Owner ID Configuration

Edit `bot.py` and change the owner ID:
```python
OWNER_ID = 7149568475  # Replace with your Telegram user ID
OWNER_USERNAME = "KD853"  # Replace with your username
```

To get your user ID:
1. Start the bot
2. Send `/id` command to the bot
3. Copy your user ID

---

## 📚 Commands

### 🌟 General Commands
```
/start - Start the bot
/help - Show help menu
/about - About the bot
/ping - Check bot status
/stats - View bot statistics
```

### 👥 Admin Commands
```
/ban [reply/id] [reason] - Ban a user
/unban <user_id> - Unban a user
/kick [reply/id] [reason] - Kick a user
/mute [reply] [duration] - Mute a user (5m, 1h, 1d)
/unmute [reply] - Unmute a user
/promote [reply] - Promote to admin
/demote [reply] - Demote from admin
/pin [reply] - Pin a message
/unpin [reply/all] - Unpin message(s)
/purge [reply] - Delete messages in range
```

### ⚠️ Warning System
```
/warn [reply] [reason] - Warn a user
/warns [reply/id] - Check warnings
/resetwarns [reply] - Reset warnings
```

### 🎯 Filters
```
/filter <keyword> <reply> - Add auto-reply filter
/stop <keyword> - Remove filter
/filters - List all filters
```

### 📝 Notes
```
/save <name> <content> - Save a note
/get <name> - Get a note
/notes - List all notes
/clear <name> - Delete a note
```

### 📜 Rules
```
/rules - View group rules
/setrules <rules> - Set group rules (Admin)
```

### 👤 User Commands
```
/id - Get your/chat ID
/userinfo [reply/id] - Get user information
/admins - List all admins
/report [reply] - Report to admins
```

### 👑 Owner Commands
```
/broadcast <message> - Broadcast to all users
```

### 🎨 Welcome System
```
/welcome <on|off> - Toggle welcome messages
/setwelcome <message> - Set custom welcome message
```

**Welcome Message Variables:**
- `{first_name}` - User's first name
- `{last_name}` - User's last name
- `{username}` - User's username
- `{mention}` - Mention user
- `{id}` - User ID

---

## 🗄️ Database Structure

The bot uses SQLite database with the following tables:

### Tables
- **users** - Store user information
- **groups** - Store group information and settings
- **warnings** - Track user warnings
- **filters** - Store auto-reply filters
- **notes** - Store saved notes
- **rules** - Store group rules
- **logs** - Log admin actions

Database file: `bot_database.db`

### Backup Database
```bash
# Manual backup
cp bot_database.db bot_database.backup.db

# Or use built-in function (add to code)
python3 -c "from database import backup_database; backup_database('backup.db')"
```

---

## 🔒 Security Features

- ✅ Admin permission checks
- ✅ Owner permission checks  
- ✅ SQL injection protection (parameterized queries)
- ✅ Rate limiting on commands
- ✅ Flood detection and auto-mute
- ✅ Error handling and logging
- ✅ Input validation

---

## 📊 Monitoring

### View Logs
```bash
# Real-time log viewing
tail -f bot.log

# Or if using systemd
sudo journalctl -u kdbot -f
```

### Log Levels
- INFO: Normal operations
- WARNING: Non-critical issues
- ERROR: Critical errors

---

## 🐛 Troubleshooting

### Bot Not Starting
```bash
# Check Python version
python3 --version  # Should be 3.11+

# Check if dependencies installed
pip3 list | grep python-telegram-bot

# Verify BOT_TOKEN is set
echo $BOT_TOKEN

# Check logs for errors
cat bot.log
```

### Bot Not Responding
```bash
# Check if bot process is running
ps aux | grep bot.py

# Check network connectivity
ping telegram.org

# Restart the bot
# For systemd:
sudo systemctl restart kdbot

# For manual:
pkill -f bot.py
python3 bot.py
```

### Database Errors
```bash
# Check if database file exists
ls -la bot_database.db

# Check permissions
chmod 644 bot_database.db

# Reinitialize database (WARNING: This deletes all data)
rm bot_database.db
python3 bot.py
```

### Permission Errors (Groups)
1. Make sure bot is admin in the group
2. Check bot has required permissions:
   - Delete messages
   - Ban users
   - Pin messages
   - Invite users

---

## 🔄 Updating the Bot

```bash
# Backup database first
cp bot_database.db backup_$(date +%Y%m%d).db

# Stop the bot
sudo systemctl stop kdbot  # For systemd
# Or: pkill -f bot.py

# Update bot files (bot.py, database.py)

# Restart the bot
sudo systemctl start kdbot  # For systemd
# Or: python3 bot.py
```

---

## 📝 File Structure

```
kd-manager-bot/
├── bot.py              # Main bot file
├── database.py         # Database operations
├── requirements.txt    # Python dependencies
├── README.md          # This file
├── bot.log            # Log file (created at runtime)
└── bot_database.db    # SQLite database (created at runtime)
```

---

## 🎨 Features Showcase

### Private Chat Interface
- Colorful inline keyboard buttons
- Category-based help system
- Statistics dashboard
- Settings panel

### Group Interface
- Command-based (no keyboards)
- Clean responses
- Minimal notification
- Rose bot inspired design

---

## 🤝 Support

For support, contact:
- **Telegram:** @KD853
- **Issues:** Open an issue on GitHub

---

## 📄 License

MIT License - Free to use and modify

---

## 🙏 Credits

- **Owner & Developer:** @KD853
- **Framework:** python-telegram-bot
- **Inspired by:** Rose Bot

---

## 🚀 Quick Start Summary

```bash
# 1. Install Python 3.11+
# 2. Get bot token from @BotFather
# 3. Install dependencies
pip install -r requirements.txt

# 4. Set bot token
export BOT_TOKEN="your_token_here"

# 5. Run the bot
python bot.py
```

---

## ⚡ Performance Tips

1. **Use VPS** for 24/7 uptime
2. **Regular backups** of database
3. **Monitor logs** for errors
4. **Keep Python updated** for security
5. **Use systemd service** for auto-restart
6. **Clean old logs** periodically

---

## 🎯 Roadmap

Future features planned:
- [ ] Web dashboard
- [ ] Multi-language support
- [ ] Advanced analytics
- [ ] Custom plugins system
- [ ] API integration
- [ ] Backup to cloud

---

**Made with ❤️ by @KD853**

**⭐ Star this project if you find it useful!**
