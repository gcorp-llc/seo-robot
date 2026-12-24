import asyncio
from playwright.async_api import Page

from config.general_settings import CAPTCHA_MAX_WAIT
from core.logger import logger


async def handle_captcha(page: Page, engine_name: str) -> bool:
    try:
        # کپچا حل نمی‌شود؛ به فراخواننده می‌گوییم ناموفق بود.
        logger.warning(f"CAPTCHA detected for {engine_name}; aborting this search.")
        return False
    except Exception as e:
        logger.error(f"❌ خطا در حل کپچا برای {engine_name}: {e}")
        return False
