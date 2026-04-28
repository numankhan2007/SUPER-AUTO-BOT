"""Welcome System — Detect new members and send welcome messages."""

import json
import logging
from bot.config import GROUP_MEMBERS_FILE, BOT_USERNAME

logger = logging.getLogger("welcome_system")


class WelcomeSystem:
    """Detect and welcome new group members."""

    def __init__(self, instagram_client):
        """
        Initialize welcome system.
        
        Args:
            instagram_client: InstagramClient instance
        """
        self.ig_client = instagram_client
        self.group_members = self.load_group_members()
        logger.info(f"✓ Welcome system initialized with {len(self.group_members)} tracked group(s)")

    def load_group_members(self) -> dict:
        """
        Load stored group member snapshots.
        
        Returns:
            dict: Format: {"thread_id": ["user_id_1", "user_id_2", ...], ...}
        """
        try:
            if GROUP_MEMBERS_FILE.exists():
                with open(GROUP_MEMBERS_FILE, "r") as f:
                    return json.load(f)
            return {}
        except Exception as e:
            logger.warning(f"⚠️  Failed to load group members: {str(e)}")
            return {}

    def save_group_members(self) -> None:
        """Save group member snapshots to file."""
        try:
            GROUP_MEMBERS_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(GROUP_MEMBERS_FILE, "w") as f:
                json.dump(self.group_members, f, indent=2)
            logger.debug(f"✓ Saved group member snapshots")
        except Exception as e:
            logger.warning(f"⚠️  Failed to save group members: {str(e)}")

    def check_new_members(self, thread_id: int) -> list:
        """
        Check for new members in a group.
        
        Args:
            thread_id: Instagram thread ID
            
        Returns:
            list: List of new user IDs (empty if none)
        """
        try:
            # Fetch current thread users
            users = self.ig_client.get_thread_users(thread_id)
            current_user_ids = {str(u.pk) for u in users}
            
            # Get previously stored user IDs
            thread_id_str = str(thread_id)
            previous_user_ids = set(self.group_members.get(thread_id_str, []))
            
            # Find new members
            new_user_ids = list(current_user_ids - previous_user_ids)
            
            # Update stored snapshot
            self.group_members[thread_id_str] = sorted(list(current_user_ids))
            self.save_group_members()
            
            if new_user_ids:
                logger.info(f"👤 {len(new_user_ids)} new member(s) detected in thread {thread_id}")
            
            return new_user_ids
            
        except Exception as e:
            logger.error(f"❌ Failed to check new members: {str(e)}")
            return []

    def get_welcome_message(self) -> str:
        """
        Get the Shadow System welcome message for new members.
        
        Returns:
            str: Welcome message
        """
        return """⚙️ [SYSTEM MESSAGE: NEW HUNTER DETECTED]

"A new presence has entered the instance. Welcome to the Raid Party.
Before you Arise, you must acknowledge the Laws of the Monarch."

⚔️ HUNTER QUALIFICATIONS
• The Awakening:      Must be an anime lover. 💖
• Dungeon Experience: Cleared at least 5 Anime Gates. 📺
• The Summoning:      Reveal your primary Waifu/Husbando. 💫

📜 COMMANDMENTS OF THE SYSTEM

1️⃣  Respect all anime & opinions. No toxicity. 🤝
2️⃣  No fights. Violators will be purged. 🚫🔥
3️⃣  No spoilers without ⚠️ tags.
4️⃣  Stay active or be removed from the party. 💬
5️⃣  Anime content ONLY. 🎌
6️⃣  No NSFW or adult content. This dungeon is sacred ground. 🔞🚫
7️⃣  No profanity or foul language. Keep comms clean, Hunter. 🧼✨

📊 INTRO FORMAT (PLAYER PROFILE)
┌─────────────────────────┐
│  Name:                  │
│  Age:                   │
│  From:                  │
│  Fav Anime:             │
│  Fav Character:         │
│  Anime Count:           │
└─────────────────────────┘

[SYSTEM] — Arise, Hunter. The Shadow Army awaits. 🖤⚔️"""

    def get_rules_message(self) -> str:
        """
        Get the rules-only message (for /rules command).

        Returns:
            str: Rules message
        """
        return """📜 LAWS OF THE SHADOW SYSTEM

1️⃣  Respect all anime & opinions. No toxicity.
2️⃣  No fights. Violators will be purged.
3️⃣  No spoilers without ⚠️ tags.
4️⃣  Stay active or be removed.
5️⃣  Anime content ONLY.
6️⃣  No NSFW or adult content.
7️⃣  No profanity. Keep comms clean.

Violate the System, and you will be purged. ⚔️"""

    def get_help_message(self) -> str:
        """
        Get the help/commands message.

        Returns:
            str: Help message
        """
        return f"""⚔️ Shadow System — Command Protocol

• @{BOT_USERNAME} <question> → Ask me anything (AI)
• /ask <question> → Ask me anything (AI)
• /imagine <prompt> → Generate an AI image
• /rules → View group rules
• /help → Show this message

The System awaits your command, Hunter. 🖤"""
