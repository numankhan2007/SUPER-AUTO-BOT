"""SUPER-AUTO-BOT — Main entry point and event loop."""

import time
import random
import signal
import logging
import sys
from datetime import datetime
from bot.config import SETTINGS, TARGET_THREADS, BOT_USERNAME
from bot.instagram_client import InstagramClient
from bot.message_handler import MessageHandler
from bot.command_router import CommandRouter

# ── Logging setup ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("super-auto-bot")

# ── Graceful shutdown ──
running = True

def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    global running
    logger.info("🛑 Shutdown signal received. Stopping gracefully...")
    running = False

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def is_sleep_hours() -> bool:
    """
    Check if current time is within configured sleep hours.
    
    Returns:
        bool: True if bot should be silent
    """
    now = datetime.now()
    rate_limit = SETTINGS.get("rate_limiting", {})
    sleep_start = rate_limit.get("sleep_start_hour", 2)
    sleep_end = rate_limit.get("sleep_end_hour", 6)
    return sleep_start <= now.hour < sleep_end


def get_poll_delay(poll_interval: int, jitter: int) -> float:
    """
    Get poll delay with random jitter.
    
    Args:
        poll_interval: Base poll interval in seconds
        jitter: Jitter range in seconds (±)
        
    Returns:
        float: Actual delay in seconds
    """
    return poll_interval + random.uniform(-jitter, jitter)


def process_thread(cmd_router, msg_handler, thread_id: int, max_per_cycle: int) -> int:
    """
    Process messages from a single thread.
    
    Args:
        cmd_router: CommandRouter instance
        msg_handler: MessageHandler instance
        thread_id: Target thread ID
        max_per_cycle: Max messages to process in this cycle
        
    Returns:
        int: Number of messages processed
    """
    try:
        # Get new messages
        new_messages = msg_handler.get_new_messages(thread_id)

        processed = 0

        # Process up to max_per_cycle messages (if any)
        if new_messages:
            for message in new_messages[:max_per_cycle]:
                try:
                    # Check if bot should respond to this message
                    if msg_handler.should_respond(message):
                        logger.info(
                            f"📨 New message from {message.user_id}: {message.text[:50]}..."
                        )

                        # Route to handler
                        cmd_router.handle(message, thread_id)
                        processed += 1

                    # Always mark as seen
                    msg_handler.mark_seen(message.id)

                except Exception as e:
                    logger.error(f"❌ Error processing message: {str(e)}")
                    msg_handler.mark_seen(message.id)
                    continue

        # Check for new members (always, even if there are no new messages)
        try:
            new_members = cmd_router.welcome_system.check_new_members(thread_id)
            if new_members:
                logger.info(f"👤 New member(s) detected in thread {thread_id}")
                cmd_router.welcome_new_member(thread_id)
        except Exception as e:
            logger.warning(f"⚠️  Error checking new members: {str(e)}")

        return processed
        
    except Exception as e:
        logger.error(f"❌ Error processing thread {thread_id}: {str(e)}")
        return 0


def main():
    """Main bot loop."""
    global running
    logger.info("=" * 60)
    logger.info("⚡ SUPER-AUTO-BOT — Shadow System v2")
    logger.info("=" * 60)
    
    # Validate configuration
    if not TARGET_THREADS:
        logger.error("❌ No target threads configured!")
        logger.error("   Run: python discover_groups.py")
        logger.error("   Then add TARGET_THREADS to your .env")
        logger.warning("⏳ Bot will stay running, but monitoring is disabled until TARGET_THREADS is set.")

        # Don't hard-exit on misconfiguration; keep the process alive so it's easy to spot.
        reminder_interval_seconds = 60
        last_reminder = 0.0
        while running:
            now = time.time()
            if now - last_reminder >= reminder_interval_seconds:
                logger.warning("TARGET_THREADS is still empty — waiting for .env update / restart.")
                last_reminder = now
            time.sleep(1)

        return True
    
    logger.info(f"🎯 Monitoring {len(TARGET_THREADS)} group chat(s)")
    logger.info(f"   Threads: {', '.join(str(t) for t in TARGET_THREADS[:3])}{'...' if len(TARGET_THREADS) > 3 else ''}")
    
    # ── Initialize components ──
    logger.info("\n🔐 Initializing Instagram client...")
    ig_client = InstagramClient()
    if not ig_client.login():
        logger.error("❌ Failed to login. Exiting.")
        return False
    
    bot_user_id = ig_client.get_user_id()
    logger.info(f"✅ Logged in as user ID: {bot_user_id}")
    
    # Initialize message handler and command router
    msg_handler = MessageHandler(ig_client, bot_user_id)
    cmd_router = CommandRouter(ig_client)
    
    # ── Bot settings ──
    bot_settings = SETTINGS.get("bot", {})
    poll_interval = bot_settings.get("poll_interval", 8)
    poll_jitter = SETTINGS.get("anti_ban", {}).get("poll_jitter", 3)
    max_per_cycle = bot_settings.get("max_messages_per_cycle", 5)
    
    logger.info(f"⏱️  Poll interval: {poll_interval}s (±{poll_jitter}s jitter)")
    logger.info(f"📦 Max messages per cycle: {max_per_cycle}")
    logger.info(f"\n🟢 Bot is now running. Press Ctrl+C to stop.\n")
    logger.info("=" * 60 + "\n")
    
    # ── Main loop ──
    cycle_count = 0
    total_processed = 0
    
    while running:
        try:
            cycle_count += 1
            cycle_start = time.time()
            
            # Check sleep hours
            if is_sleep_hours():
                logger.debug("⏸️  Sleep hours active, skipping poll")
                delay = get_poll_delay(poll_interval, poll_jitter)
                time.sleep(delay)
                continue
            
            # Log cycle info every 10 cycles
            if cycle_count % 10 == 1:
                logger.info(f"📊 Cycle #{cycle_count} | Total processed: {total_processed}")
                cmd_router.rate_limiter.log_status()
            
            # Poll each thread
            cycle_messages = 0
            for thread_id in TARGET_THREADS:
                messages_in_thread = process_thread(
                    cmd_router, msg_handler, thread_id, max_per_cycle
                )
                cycle_messages += messages_in_thread
            
            total_processed += cycle_messages
            
            # Calculate poll delay
            cycle_time = time.time() - cycle_start
            delay = get_poll_delay(poll_interval, poll_jitter)
            
            # Ensure minimum delay
            actual_sleep = max(0, delay - cycle_time)
            
            if cycle_messages > 0 or cycle_count % 100 == 0:
                logger.debug(
                    f"⏰ Cycle took {cycle_time:.2f}s, sleeping {actual_sleep:.2f}s"
                )
            
            time.sleep(actual_sleep)
            
        except KeyboardInterrupt:
            logger.info("\n🛑 Shutdown requested")
            running = False
        except Exception as e:
            logger.error(f"❌ Unexpected error in main loop: {str(e)}")
            # Wait before retrying
            time.sleep(5)
    
    # ── Cleanup ──
    logger.info("\n" + "=" * 60)
    logger.info(f"✅ Bot stopped gracefully")
    logger.info(f"📊 Final stats:")
    logger.info(f"   Cycles: {cycle_count}")
    logger.info(f"   Messages processed: {total_processed}")
    logger.info("=" * 60)
    
    return True


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except Exception as e:
        logger.error(f"❌ Fatal error: {str(e)}")
        sys.exit(1)
