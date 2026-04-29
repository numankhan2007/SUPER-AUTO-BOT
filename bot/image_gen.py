"""Image Generation — Pollinations.ai integration for AI image generation."""

import requests
import logging
import time
import glob
from pathlib import Path
from urllib.parse import quote
from bot.config import DATA_DIR

logger = logging.getLogger("image_gen")

# Ensure data directory exists
DATA_DIR.mkdir(parents=True, exist_ok=True)


def generate_image(prompt: str) -> str | None:
    """
    Generate an image using Pollinations.ai.
    
    Args:
        prompt: Image generation prompt
        
    Returns:
        str: Path to local image file, or None if failed
    """
    if not prompt or not prompt.strip():
        logger.warning("⚠️  Empty prompt, skipping image generation")
        return None
    
    try:
        # Encode prompt for URL
        encoded_prompt = quote(prompt, safe="")
        
        # Build Pollinations URL
        url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width=1024&height=1024&model=flux&nologo=true&enhance=true"
        )
        
        logger.info(f"🎨 Generating image: {prompt[:50]}...")
        
        # Download image with long timeout (generation takes time)
        response = requests.get(url, timeout=120, stream=True)
        
        if response.status_code != 200:
            logger.error(f"❌ Pollinations error {response.status_code}")
            return None
        
        # Save to temp file
        timestamp = int(time.time())
        image_path = DATA_DIR / f"temp_image_{timestamp}.jpg"
        
        with open(image_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        file_size = image_path.stat().st_size / 1024 / 1024  # MB
        logger.info(f"✓ Image saved: {image_path} ({file_size:.2f} MB)")
        
        return str(image_path)
        
    except requests.exceptions.Timeout:
        logger.error("❌ Pollinations timeout (120s)")
        return None
    except requests.exceptions.ConnectionError:
        logger.error("❌ Connection error to Pollinations.ai")
        return None
    except Exception as e:
        logger.error(f"❌ Image generation failed: {str(e)}")
        return None


def cleanup_temp_images(max_age_hours: int = 1) -> int:
    """
    Delete old temporary image files.
    
    Args:
        max_age_hours: Delete files older than this many hours
        
    Returns:
        int: Number of files deleted
    """
    try:
        current_time = time.time()
        max_age_seconds = max_age_hours * 3600
        deleted_count = 0
        
        # Find all temp image files
        temp_files = glob.glob(str(DATA_DIR / "temp_image_*.jpg"))
        
        for file_path in temp_files:
            try:
                file_mtime = Path(file_path).stat().st_mtime
                age_seconds = current_time - file_mtime
                
                if age_seconds > max_age_seconds:
                    Path(file_path).unlink()
                    deleted_count += 1
                    logger.debug(f"✓ Deleted old temp image: {file_path}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to delete {file_path}: {str(e)}")
        
        if deleted_count > 0:
            logger.info(f"✓ Cleaned up {deleted_count} old temp image(s)")
        
        return deleted_count
        
    except Exception as e:
        logger.error(f"❌ Cleanup failed: {str(e)}")
        return 0
