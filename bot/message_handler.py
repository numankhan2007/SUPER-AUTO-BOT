"""Message Handler — Parse messages, detect @mentions, track seen messages."""

import json
import logging
from pathlib import Path
from bot.config import SEEN_MESSAGES_FILE, BOT_USERNAME

logger = logging.getLogger("message_handler")


class MessageHandler:
    """Handle message parsing, @mention detection, and deduplication."""

    def __init__(self, instagram_client, bot_user_id: int):
        """
        Initialize message handler.
        
        Args:
            instagram_client: InstagramClient instance
            bot_user_id: The bot's Instagram user ID
        """
        self.ig_client = instagram_client
        self.bot_user_id = bot_user_id
        self.seen_messages = self.load_seen_messages()
        self.save_counter = 0  # Save every N marks
        
        logger.info(f"✓ Message handler initialized with {len(self.seen_messages)} cached messages")

    def load_seen_messages(self) -> set:
        """
        Load set of seen message IDs from file.
        
        Returns:
            set: Set of message IDs already processed
        """
        try:
            if SEEN_MESSAGES_FILE.exists():
                with open(SEEN_MESSAGES_FILE, "r") as f:
                    data = json.load(f)
                    # Keep only last 5000 IDs
                    return set(data[-5000:]) if isinstance(data, list) else set()
            return set()
        except Exception as e:
            logger.warning(f"⚠️  Failed to load seen messages: {str(e)}")
            return set()

    def save_seen_messages(self) -> None:
        """Save seen message IDs to file (keep last 5000 only)."""
        try:
            data = sorted(list(self.seen_messages))[-5000:]
            SEEN_MESSAGES_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(SEEN_MESSAGES_FILE, "w") as f:
                json.dump(data, f)
            logger.debug(f"✓ Saved {len(data)} seen message IDs")
        except Exception as e:
            logger.warning(f"⚠️  Failed to save seen messages: {str(e)}")

    def mark_seen(self, message_id: str) -> None:
        """
        Mark a message as seen.
        
        Args:
            message_id: Message ID to mark
        """
        self.seen_messages.add(str(message_id))
        self.save_counter += 1
        
        # Auto-save every 50 additions
        if self.save_counter >= 50:
            self.save_seen_messages()
            self.save_counter = 0

    def is_seen(self, message_id: str) -> bool:
        """
        Check if a message has been seen before.
        
        Args:
            message_id: Message ID to check
            
        Returns:
            bool: True if message was already processed
        """
        return str(message_id) in self.seen_messages

    def get_new_messages(self, thread_id: int) -> list:
        """
        Get new, unprocessed messages from a thread.
        
        Args:
            thread_id: Instagram thread ID
            
        Returns:
            list: List of new Message objects
        """
        try:
            # Fetch recent messages
            messages = self.ig_client.get_thread_messages(thread_id, amount=20)
            
            if not messages:
                return []
            
            # Filter: exclude seen messages and messages from bot itself
            new_messages = [
                msg for msg in messages
                if not self.is_seen(msg.id) and msg.user_id != self.bot_user_id
            ]
            
            # Sort by timestamp (oldest first — process chronologically)
            new_messages = sorted(new_messages, key=lambda m: m.timestamp or 0)
            
            return new_messages
            
        except Exception as e:
            logger.error(f"❌ Failed to get new messages from thread {thread_id}: {str(e)}")
            return []

    def is_bot_mentioned(self, message) -> bool:
        """
        Check if bot was mentioned in the message.
        
        Args:
            message: Message object
            
        Returns:
            bool: True if bot username was mentioned
        """
        if not message.text:
            return False
        
        mention_pattern = f"@{BOT_USERNAME}".lower()
        return mention_pattern in message.text.lower()

    def is_command(self, message) -> bool:
        """
        Check if message is a command.
        
        Args:
            message: Message object
            
        Returns:
            bool: True if message starts with a command
        """
        if not message.text:
            return False
        
        text = message.text.strip().lower()
        commands = ["/imagine", "/ask", "/help", "/rules", "/commands", "/start", "/laws"]
        
        return any(text.startswith(cmd) for cmd in commands)

    def extract_mention_text(self, message_text: str) -> str:
        """
        Remove @mention from message text.
        
        Args:
            message_text: Original message text
            
        Returns:
            str: Text with @mention removed, trimmed
        """
        mention_pattern = f"@{BOT_USERNAME}"
        # Case-insensitive removal
        text = message_text
        for i, char in enumerate(message_text.lower()):
            if message_text.lower()[i:i+len(mention_pattern)] == mention_pattern.lower():
                text = message_text[:i] + message_text[i+len(mention_pattern):]
                break
        
        return text.strip()

    def should_respond(self, message) -> bool:
        """
        Determine if bot should respond to this message.
        
        Args:
            message: Message object
            
        Returns:
            bool: True if message is for the bot
        """
        if not message or not message.text:
            return False
        
        # Check if mentioned or is a command
        return self.is_bot_mentioned(message) or self.is_command(message)

    def get_response_prompt(self, message) -> str:
        """
        Extract the actual prompt/query from a message.
        
        Args:
            message: Message object
            
        Returns:
            str: The prompt to send to AI or processor
        """
        text = message.text.strip() if message.text else ""
        
        if not text:
            return ""
        
        # Handle commands
        if text.lower().startswith("/imagine "):
            return text[9:].strip()
        elif text.lower().startswith("/ask "):
            return text[5:].strip()
        
        # Handle mentions
        if self.is_bot_mentioned(message):
            return self.extract_mention_text(text)
        
        return text
