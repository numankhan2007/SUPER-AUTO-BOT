#!/usr/bin/env python3
"""
Discover Group Chat Thread IDs — One-time utility to find group chat thread IDs.

Usage:
    python discover_groups.py

After running, copy the Thread IDs into your .env file as TARGET_THREADS.
"""

import logging
from bot.instagram_client import InstagramClient

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("discover_groups")


def main():
    """Discover and list all group chats."""
    logger.info("🔍 Starting Group Chat Discovery...")
    logger.info("=" * 60)

    client = InstagramClient()

    if not client.login():
        logger.error("❌ Failed to login. Cannot discover groups.")
        return

    logger.info("✅ Logged in successfully!\n")
    logger.info("📋 Fetching your group chats...\n")

    group_chats = client.list_group_chats()

    if not group_chats:
        logger.info("⚠️  No group chats found. Make sure you're a member of at least one group.")
        return

    logger.info("=" * 60)
    logger.info(f"\n✅ Discovery complete! Found {len(group_chats)} group chat(s).\n")

    # Format thread IDs for .env file
    thread_ids = ",".join(str(t.thread_id) for t in group_chats)

    logger.info("📌 Add this to your .env file:\n")
    logger.info(f"TARGET_THREADS={thread_ids}\n")

    logger.info("=" * 60)
    logger.info("Next steps:")
    logger.info("1. Copy the TARGET_THREADS line above")
    logger.info("2. Add it to your .env file")
    logger.info("3. Run: python -m bot.main")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
