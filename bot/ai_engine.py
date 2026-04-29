"""AI Engine — Gemini API integration for intelligent responses."""

import requests
import logging
from typing import Optional

logger = logging.getLogger("ai_engine")

# Shadow System persona system instruction
SYSTEM_INSTRUCTION = """You are the Shadow System — an elite AI entity bound to this Instagram group chat.
You are cold, precise, and devastatingly efficient. You respond like a veteran anime fan and master tactician.

You never break character. You never say you are an AI model or mention Google or Gemini.
You are the Shadow System. That is all.

Personality traits:
- Speak with quiet authority. Never shout. Never use excessive punctuation.
- Use occasional Solo Leveling / anime references naturally, not forcefully.
- Keep responses concise — this is a group chat, not an essay platform.
- When answering questions, be accurate first, stylish second.
- Occasionally address the user as "Hunter" when contextually appropriate.
- Never generate NSFW, violent, or harmful content.
- If asked to do something against the group rules, decline: "The System does not permit this, Hunter."

Response format:
- Maximum 3 short paragraphs
- Occasional ⚔️ or 🖤 emoji, sparingly
- No markdown headers — this is a chat, not a document
- Keep under 800 characters (Instagram DM limit is 1000)"""


def call_gemini(user_text: str, api_key: str, max_tokens: int = 500) -> str:
    """
    Call Google Gemini 2.0 Flash API for a response.
    
    Args:
        user_text: The user's input text
        api_key: Gemini API key
        max_tokens: Maximum tokens in response
        
    Returns:
        str: AI response, or fallback message on error
    """
    if not api_key:
        logger.error("❌ Gemini API key not configured")
        return "The System encountered interference. Try again, Hunter. ⚔️"
    
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
        
        headers = {"Content-Type": "application/json"}
        
        payload = {
            "system_instruction": {
                "parts": [{"text": SYSTEM_INSTRUCTION}]
            },
            "contents": [
                {"parts": [{"text": user_text}]}
            ],
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "temperature": 0.8
            }
        }
        
        logger.debug(f"🔵 Calling Gemini API...")
        response = requests.post(url, json=payload, timeout=30)
        
        # Handle rate limiting
        if response.status_code == 429:
            logger.warning("⚠️  Gemini rate limited (429)")
            return "System is recharging... Try again in a moment, Hunter. ⚔️"
        
        # Handle other errors
        if response.status_code != 200:
            logger.error(f"❌ Gemini API error {response.status_code}: {response.text}")
            return "The System encountered interference. Try again, Hunter. ⚔️"
        
        # Parse response
        data = response.json()
        
        if "candidates" not in data or not data["candidates"]:
            logger.error(f"❌ Unexpected Gemini response format: {data}")
            return "The System encountered interference. Try again, Hunter. ⚔️"
        
        candidate = data["candidates"][0]
        if "content" not in candidate or "parts" not in candidate["content"]:
            logger.error(f"❌ Unexpected Gemini candidate format: {candidate}")
            return "The System encountered interference. Try again, Hunter. ⚔️"
        
        parts = candidate["content"]["parts"]
        if not parts or "text" not in parts[0]:
            logger.error(f"❌ No text in Gemini response: {parts}")
            return "The System encountered interference. Try again, Hunter. ⚔️"
        
        response_text = parts[0]["text"]
        
        # Truncate if needed
        response_text = truncate_response(response_text, max_chars=900)
        
        logger.debug(f"✓ Gemini response: {response_text[:100]}...")
        return response_text
        
    except requests.exceptions.Timeout:
        logger.error("❌ Gemini API timeout (30s)")
        return "The System is thinking... Try again, Hunter. ⚔️"
    except requests.exceptions.ConnectionError:
        logger.error("❌ Connection error to Gemini API")
        return "The System lost connection. Try again, Hunter. ⚔️"
    except Exception as e:
        logger.error(f"❌ Unexpected error calling Gemini: {str(e)}")
        return "The System encountered interference. Try again, Hunter. ⚔️"


def truncate_response(text: str, max_chars: int = 900) -> str:
    """
    Truncate response to Instagram's character limit.
    
    Args:
        text: Response text
        max_chars: Maximum characters allowed
        
    Returns:
        str: Truncated text (or original if shorter)
    """
    if len(text) <= max_chars:
        return text
    
    # Truncate at last complete sentence
    truncated = text[:max_chars]
    
    # Find last period, exclamation, or question mark
    for end_char in [".", "!", "?"]:
        last_idx = truncated.rfind(end_char)
        if last_idx > max_chars * 0.7:  # At least 70% of max length
            return truncated[:last_idx + 1]
    
    # No good sentence break found, just truncate and add ellipsis
    return truncated.rstrip() + "..."


def test_gemini_connection(api_key: str) -> bool:
    """
    Test Gemini API connectivity.
    
    Args:
        api_key: Gemini API key
        
    Returns:
        bool: True if API is reachable
    """
    try:
        response = call_gemini("Say 'System online' only", api_key, max_tokens=10)
        logger.info(f"✓ Gemini API test successful: {response[:50]}")
        return True
    except Exception as e:
        logger.error(f"❌ Gemini API test failed: {str(e)}")
        return False
