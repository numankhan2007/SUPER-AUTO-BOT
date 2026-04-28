"""Command Router — Route commands to appropriate handlers."""

import time
import random
import logging
from bot.config import SETTINGS, GEMINI_API_KEY, BOT_USERNAME
from bot.ai_engine import call_gemini, truncate_response
from bot.image_gen import generate_image, cleanup_temp_images
from bot.welcome_system import WelcomeSystem
from bot.rate_limiter import RateLimiter

logger = logging.getLogger("command_router")


class CommandRouter:
    """Route incoming messages to appropriate handlers."""

    def __init__(self, instagram_client):
        """
        Initialize command router.
        
        Args:
            instagram_client: InstagramClient instance
        """
        self.ig_client = instagram_client
        self.ai_engine = None  # Will use call_gemini directly
        self.image_gen = None  # Will use generate_image directly
        self.welcome_system = WelcomeSystem(instagram_client)
        self.rate_limiter = RateLimiter()
        self.bot_settings = SETTINGS.get("bot", {})
        
        logger.info("✓ Command router initialized")

    def handle(self, message, thread_id: int) -> bool:
        """
        Main message handler — route to appropriate handler.
        
        Args:
            message: Message object
            thread_id: Instagram thread ID
            
        Returns:
            bool: True if message was handled
        """
        if not message or not message.text:
            return False
        
        text = message.text.strip()
        if not text:
            return False
        
        # Check rate limit first
        if not self.rate_limiter.can_send():
            logger.debug("⏳ Rate limit active, skipping response")
            return False
        
        # Apply human-like response delay
        delay = random.uniform(
            self.bot_settings.get("response_delay_min", 1.5),
            self.bot_settings.get("response_delay_max", 4.0),
        )
        time.sleep(delay)
        
        # Route to handler
        handled = False
        
        if text.lower().startswith("/imagine "):
            prompt = text[9:].strip()
            handled = self._handle_imagine(prompt, thread_id)
        
        elif text.lower().startswith("/ask "):
            query = text[5:].strip()
            handled = self._handle_ask(query, thread_id)
        
        elif text.lower().strip() in ("/help", "/commands", "/start"):
            handled = self._handle_help(thread_id)
        
        elif text.lower().strip() in ("/rules", "/laws"):
            handled = self._handle_rules(thread_id)
        
        elif f"@{BOT_USERNAME}".lower() in text.lower():
            # Remove the @mention and treat the rest as a question
            clean_text = self._remove_mention(text)
            if clean_text:
                handled = self._handle_ask(clean_text, thread_id)
        
        # Record the send for rate limiting
        if handled:
            self.rate_limiter.record_send()
        
        return handled

    def _handle_ask(self, query: str, thread_id: int) -> bool:
        """
        Handle AI chat request.
        
        Args:
            query: The user's question
            thread_id: Target thread
            
        Returns:
            bool: True if successful
        """
        if not query:
            return False
        
        try:
            logger.info(f"🧠 Processing AI query: {query[:50]}...")
            response = call_gemini(query, GEMINI_API_KEY)
            
            if not response:
                logger.warning("⚠️  Empty response from Gemini")
                return False
            
            # Truncate if needed
            response = truncate_response(response, max_chars=900)
            
            # Send response
            success = self.ig_client.send_message(thread_id, response)
            
            if success:
                logger.info(f"✓ AI response sent to thread {thread_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to handle ask: {str(e)}")
            return False

    def _handle_imagine(self, prompt: str, thread_id: int) -> bool:
        """
        Handle image generation request.
        
        Args:
            prompt: Image generation prompt
            thread_id: Target thread
            
        Returns:
            bool: True if successful
        """
        if not prompt:
            return False
        
        try:
            # Send "generating" message
            generating_msg = "⚙️ Generating image... Stand by, Hunter."
            self.ig_client.send_message(thread_id, generating_msg)
            
            # Generate image
            logger.info(f"🎨 Generating image: {prompt[:50]}...")
            image_path = generate_image(prompt)
            
            if not image_path:
                logger.warning("⚠️  Image generation failed")
                error_msg = "⚔️ Image generation failed. Try again, Hunter."
                self.ig_client.send_message(thread_id, error_msg)
                return False
            
            # Send image
            success = self.ig_client.send_image(thread_id, image_path)
            
            if success:
                logger.info(f"✓ Image sent to thread {thread_id}")
                # Optionally send caption
                caption = f"🖤 Generated: {prompt[:100]}"
                self.ig_client.send_message(thread_id, caption)
            
            # Cleanup old temp files
            cleanup_temp_images(max_age_hours=1)
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to handle imagine: {str(e)}")
            return False

    def _handle_help(self, thread_id: int) -> bool:
        """
        Send help/commands message.
        
        Args:
            thread_id: Target thread
            
        Returns:
            bool: True if sent successfully
        """
        try:
            help_msg = self.welcome_system.get_help_message()
            success = self.ig_client.send_message(thread_id, help_msg)
            
            if success:
                logger.info(f"✓ Help message sent to thread {thread_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to send help: {str(e)}")
            return False

    def _handle_rules(self, thread_id: int) -> bool:
        """
        Send group rules message.
        
        Args:
            thread_id: Target thread
            
        Returns:
            bool: True if sent successfully
        """
        try:
            rules_msg = self.welcome_system.get_rules_message()
            success = self.ig_client.send_message(thread_id, rules_msg)
            
            if success:
                logger.info(f"✓ Rules message sent to thread {thread_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to send rules: {str(e)}")
            return False

    def _remove_mention(self, text: str) -> str:
        """
        Remove @bot_name mention from message.
        
        Args:
            text: Original message
            
        Returns:
            str: Message with mention removed
        """
        mention_pattern = f"@{BOT_USERNAME}"
        # Case-insensitive search
        text_lower = text.lower()
        mention_lower = mention_pattern.lower()
        
        idx = text_lower.find(mention_lower)
        if idx != -1:
            # Remove the mention
            result = text[:idx] + text[idx + len(mention_pattern):]
            return result.strip()
        
        return text.strip()

    def welcome_new_member(self, thread_id: int) -> bool:
        """
        Send welcome message to thread (for new members).
        
        Args:
            thread_id: Target thread
            
        Returns:
            bool: True if sent successfully
        """
        try:
            welcome_msg = self.welcome_system.get_welcome_message()
            success = self.ig_client.send_message(thread_id, welcome_msg)
            
            if success:
                logger.info(f"✓ Welcome message sent to thread {thread_id}")
            
            return success
            
        except Exception as e:
            logger.error(f"❌ Failed to send welcome: {str(e)}")
            return False
