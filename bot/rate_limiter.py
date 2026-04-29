"""Rate Limiter — Anti-ban rate limiting and safety enforcement."""

import time
import logging
from datetime import datetime
from bot.config import SETTINGS

logger = logging.getLogger("rate_limiter")


class RateLimiter:
    """Rate limiting to prevent Instagram ban."""

    def __init__(self):
        """Initialize rate limiter with settings from config."""
        self.settings = SETTINGS.get("rate_limiting", {})
        self.anti_ban = SETTINGS.get("anti_ban", {})
        
        # State tracking
        self.sends_this_hour = []      # Timestamps
        self.sends_today = []          # Timestamps
        self.consecutive_count = 0     # Messages without break
        self.last_send_time = 0        # Last send timestamp
        self.last_break_time = 0       # Last idle break timestamp
        
        # Settings
        self.max_messages_per_hour = self.settings.get("max_messages_per_hour", 30)
        self.max_messages_per_day = self.settings.get("max_messages_per_day", 200)
        self.cooldown_between_responses = self.settings.get("cooldown_between_responses", 10)
        self.sleep_start_hour = self.settings.get("sleep_start_hour", 2)
        self.sleep_end_hour = self.settings.get("sleep_end_hour", 6)
        self.max_consecutive_responses = self.anti_ban.get("max_consecutive_responses", 5)
        self.break_after_consecutive = self.anti_ban.get("break_after_consecutive", 30)
        
        logger.info(f"✓ Rate limiter initialized:")
        logger.info(f"  - {self.max_messages_per_hour} msg/hour")
        logger.info(f"  - {self.max_messages_per_day} msg/day")
        logger.info(f"  - {self.cooldown_between_responses}s cooldown between responses")
        logger.info(f"  - {self.max_consecutive_responses} max consecutive before break")
        logger.info(f"  - Sleep hours: {self.sleep_start_hour}:00 - {self.sleep_end_hour}:00")

    def can_send(self) -> bool:
        """
        Check if bot can send a message.
        
        Returns:
            bool: True if all rate limits are satisfied
        """
        current_time = time.time()
        now = datetime.now()
        
        # ── Check sleep hours ──
        if self.sleep_start_hour <= now.hour < self.sleep_end_hour:
            logger.debug(f"⏸️  Sleep hours active ({self.sleep_start_hour}-{self.sleep_end_hour})")
            return False
        
        # ── Clean up old timestamps ──
        hour_ago = current_time - 3600
        day_ago = current_time - 86400
        
        self.sends_this_hour = [t for t in self.sends_this_hour if t > hour_ago]
        self.sends_today = [t for t in self.sends_today if t > day_ago]
        
        # ── Check hourly limit ──
        if len(self.sends_this_hour) >= self.max_messages_per_hour:
            logger.warning(
                f"⏳ Hourly limit reached ({len(self.sends_this_hour)}/{self.max_messages_per_hour})"
            )
            return False
        
        # ── Check daily limit ──
        if len(self.sends_today) >= self.max_messages_per_day:
            logger.warning(
                f"🛑 Daily limit reached ({len(self.sends_today)}/{self.max_messages_per_day})"
            )
            return False
        
        # ── Check cooldown between responses ──
        if current_time - self.last_send_time < self.cooldown_between_responses:
            logger.debug(
                f"⏱️  Cooldown active ({self.cooldown_between_responses}s)"
            )
            return False
        
        # ── Check consecutive limit ──
        if self.consecutive_count >= self.max_consecutive_responses:
            # Need to take a break
            break_duration = self.break_after_consecutive
            time_since_break = current_time - self.last_break_time
            
            if time_since_break < break_duration:
                remaining = break_duration - time_since_break
                logger.debug(
                    f"🔄 Consecutive limit reached. Breaking for {remaining:.0f}s more"
                )
                return False
            else:
                # Break is over
                logger.info("✓ Break finished, resuming responses")
                self.consecutive_count = 0
                self.last_break_time = current_time
        
        return True

    def record_send(self) -> None:
        """Record that a message was sent."""
        current_time = time.time()
        self.sends_this_hour.append(current_time)
        self.sends_today.append(current_time)
        self.consecutive_count += 1
        self.last_send_time = current_time
        
        logger.debug(
            f"📤 Send recorded: {len(self.sends_this_hour)}/hr, "
            f"{len(self.sends_today)}/day, {self.consecutive_count} consecutive"
        )

    def reset_consecutive(self) -> None:
        """Reset consecutive counter after idle time."""
        self.consecutive_count = 0
        self.last_break_time = time.time()
        logger.debug("🔄 Consecutive counter reset")

    def get_status(self) -> dict:
        """
        Get current rate limit status.
        
        Returns:
            dict: Status information
        """
        return {
            "sends_this_hour": len(self.sends_this_hour),
            "max_per_hour": self.max_messages_per_hour,
            "sends_today": len(self.sends_today),
            "max_per_day": self.max_messages_per_day,
            "consecutive": self.consecutive_count,
            "max_consecutive": self.max_consecutive_responses,
            "can_send": self.can_send(),
            "time_since_last_send": time.time() - self.last_send_time,
        }

    def log_status(self) -> None:
        """Log current rate limit status."""
        status = self.get_status()
        logger.info(
            f"📊 Rate Limit Status: "
            f"{status['sends_this_hour']}/{status['max_per_hour']} (hr) | "
            f"{status['sends_today']}/{status['max_per_day']} (day) | "
            f"{status['consecutive']}/{status['max_consecutive']} (consecutive) | "
            f"Can Send: {'✅' if status['can_send'] else '⛔'}"
        )
