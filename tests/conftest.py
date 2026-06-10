import os


os.environ.setdefault("SECRET_KEY", "test-secret")
os.environ.setdefault("DATABASE_URL", "postgresql://pontobot:pontobot@localhost:5433/pontobot_db")
os.environ.setdefault("DISCORD_TOKEN", "test-discord-token")
os.environ.setdefault("DISCORD_GUILD_ID", "test-guild-id")
os.environ.setdefault("INTERNAL_API_TOKEN", "test-internal-token")
os.environ.setdefault("WORKDAY_EXPECTED_HOURS", "6")
os.environ.setdefault("BREAK_MINUTES", "20")
os.environ.setdefault("END_OF_DAY_REMINDER_TIME", "14:00")
os.environ.setdefault("END_OF_DAY_REMINDER_GRACE_MINUTES", "0")
os.environ.setdefault("ADMIN_DISCORD_IDS", "100,200")
