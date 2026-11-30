import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch


BOT_DIR = Path(__file__).resolve().parents[1] / "tools" / "discord-bot"
sys.path.insert(0, str(BOT_DIR))

import config
import dotenv


_TEST_CONFIG = SimpleNamespace(
    discord_token="",
    github_token="",
    guild_id=101,
    feedback_channel_id=202,
    updates_channel_id=None,
    maintainer_id=None,
    poll_interval_seconds=300,
    database_path=Path(tempfile.gettempdir()) / "grindonly-test-bot.sqlite3",
)

with patch.object(dotenv, "load_dotenv"), patch.object(
    config,
    "load_config",
    return_value=_TEST_CONFIG,
):
    import bot  # noqa: E402
