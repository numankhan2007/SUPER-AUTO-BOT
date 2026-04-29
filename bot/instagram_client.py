"""Instagram Client — Session management, login, messaging, group chat operations."""

import json
import time
import logging
from pathlib import Path
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, BadPassword, ChallengeRequired, TwoFactorRequired, PleaseWaitFewMinutes
from bot.config import (
    SESSION_FILE,
    INSTAGRAM_USERNAME,
    INSTAGRAM_PASSWORD,
    BOT_USERNAME,
    PROXY_URL,
    SETTINGS,
)

logger = logging.getLogger("instagram_client")


class InstagramClient:
    """Instagram client with session persistence and group chat support."""

    def __init__(self):
        """Initialize Instagram client with device fingerprinting."""
        self.client = Client()
        self.logged_in = False
        self.user_id = None

        # Set consistent device fingerprint (Samsung Galaxy S21, Android 12)
        # This reduces ban risk — Instagram sees the same "device" every time
        self.client.set_user_agent(
            "Instagram 305.0.0.0.0 Android (31/12; 420dpi; 1080x2316; samsung; SM-G991B; davinci; qcom; en_US; 531870222)"
        )

        # Set device settings for consistency
        self.client.set_device({
            "app_version": "305.0.0.0.0",
            "android_version": 31,
            "android_release": "12",
            "dpi": "420dpi",
            "resolution": "1080x2316",
            "chipset": "qcom",
            "device_model": "SM-G991B",
            "device_brand": "samsung",
        })

        # Set proxy if provided
        if PROXY_URL:
            self.client.proxy = PROXY_URL
            logger.info(f"✓ Proxy set: {PROXY_URL}")

    def login(self) -> bool:
        """
        Login to Instagram with session persistence.
        
        Returns:
            bool: True if login successful, False otherwise
        """
        logger.info("🔐 Attempting Instagram login...")

        try:
            # Try to load existing session first
            if SESSION_FILE.exists():
                logger.info(f"📂 Loading session from {SESSION_FILE}")
                with open(SESSION_FILE, "r") as f:
                    session_data = json.load(f)
                    self.client.set_settings(session_data)

                # Validate the session by fetching timeline
                try:
                    self.client.get_timeline_feed()
                    self.logged_in = True
                    self.user_id = self.client.user_id
                    logger.info(f"✅ Session loaded successfully. User ID: {self.user_id}")
                    return True
                except LoginRequired:
                    logger.warning("⚠️  Session expired. Performing fresh login.")
                    SESSION_FILE.unlink()  # Delete old session

            # Fresh login
            logger.info(f"🔑 Logging in as {INSTAGRAM_USERNAME}...")
            self.client.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
            self.logged_in = True
            self.user_id = self.client.user_id
            self._save_session()
            logger.info(f"✅ Login successful. User ID: {self.user_id}")
            return True

        except BadPassword:
            logger.error("❌ Invalid password. Please check your credentials.")
            return False
        except ChallengeRequired:
            logger.error("❌ Challenge required. Please complete the challenge on Instagram manually.")
            return False
        except TwoFactorRequired:
            logger.error("❌ 2FA required. Please verify on Instagram and try again.")
            return False
        except PleaseWaitFewMinutes:
            logger.error("❌ Instagram rate limited. Please wait a few minutes.")
            return False
        except Exception as e:
            logger.error(f"❌ Login failed: {str(e)}")
            return False

    def _save_session(self) -> None:
        """Save current session to file for future logins."""
        try:
            session_data = self.client.get_settings()
            SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(SESSION_FILE, "w") as f:
                json.dump(session_data, f, indent=2)
            logger.debug(f"✓ Session saved to {SESSION_FILE}")
        except Exception as e:
            logger.warning(f"⚠️  Failed to save session: {str(e)}")

    def list_group_chats(self) -> list:
        """
        List all group chats the account is member of.
        
        Returns:
            list: List of group chat threads with info
        """
        try:
            logger.info("📋 Fetching group chats...")
            threads = self.client.direct_threads(amount=50)
            group_chats = [t for t in threads if t.is_group]

            if not group_chats:
                logger.warning("⚠️  No group chats found.")
                return []

            logger.info(f"✅ Found {len(group_chats)} group chat(s):\n")
            for thread in group_chats:
                print(f"  📌 {thread.thread_title}")
                print(f"     Thread ID: {thread.thread_id}")
                print(f"     Members: {len(thread.users)}")
                print(f"     Usernames: {', '.join([u.username for u in thread.users])}")
                print()

            return group_chats

        except Exception as e:
            logger.error(f"❌ Failed to list group chats: {str(e)}")
            return []

    def get_thread_messages(self, thread_id: int, amount: int = 20) -> list:
        """
        Get messages from a group chat thread.
        
        Args:
            thread_id: Instagram thread ID
            amount: Number of messages to fetch
            
        Returns:
            list: List of messages
        """
        try:
            thread = self.client.direct_thread(thread_id=thread_id, amount=amount)
            if thread and thread.messages:
                return thread.messages
            return []
        except Exception as e:
            logger.error(f"❌ Failed to get messages from thread {thread_id}: {str(e)}")
            return []

    def get_thread_users(self, thread_id: int) -> list:
        """
        Get list of users in a group chat thread.
        
        Args:
            thread_id: Instagram thread ID
            
        Returns:
            list: List of user objects
        """
        try:
            thread = self.client.direct_thread(thread_id=thread_id)
            if thread and thread.users:
                return thread.users
            return []
        except Exception as e:
            logger.error(f"❌ Failed to get thread users: {str(e)}")
            return []

    def send_message(self, thread_id: int, text: str) -> bool:
        """
        Send a text message to a group chat.
        
        Args:
            thread_id: Instagram thread ID
            text: Message text
            
        Returns:
            bool: True if sent successfully
        """
        try:
            if not text.strip():
                logger.warning("⚠️  Empty message, skipping send.")
                return False

            self.client.direct_send(text, thread_ids=[int(thread_id)])
            self._save_session()
            logger.info(f"✓ Message sent to thread {thread_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to send message to thread {thread_id}: {str(e)}")
            return False

    def send_image(self, thread_id: int, image_path: str) -> bool:
        """
        Send an image to a group chat.
        
        Args:
            thread_id: Instagram thread ID
            image_path: Path to image file
            
        Returns:
            bool: True if sent successfully
        """
        try:
            self.client.direct_send_photo(path=Path(image_path), thread_ids=[int(thread_id)])
            self._save_session()
            logger.info(f"✓ Image sent to thread {thread_id}")
            return True

        except Exception as e:
            logger.error(f"❌ Failed to send image to thread {thread_id}: {str(e)}")
            return False

    def direct_send_seen(self, thread_id: int) -> bool:
        """
        Mark messages as seen in a thread (if supported by instagrapi).
        
        Args:
            thread_id: Instagram thread ID
            
        Returns:
            bool: True if successful
        """
        try:
            # Some versions support this — wrap in try/except
            self.client.direct_send_seen(thread_id)
            return True
        except Exception:
            # Not all versions support this, silently fail
            return False

    def get_user_id(self) -> int:
        """
        Get the current logged-in user's ID.
        
        Returns:
            int: User ID
        """
        return self.user_id if self.logged_in else None
