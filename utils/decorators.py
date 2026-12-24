import asyncio
import time
from functools import wraps


def retry_decorator(max_retries=3, delay=1):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise
                    await asyncio.sleep(delay * (2**attempt))
            return None

        return wrapper

    return decorator


def benchmark_decorator(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start = time.time()
        result = await func(*args, **kwargs)
        end = time.time()
        from core.logger import logger

        logger.info(f"زمان اجرا {func.__name__}: {end - start:.2f} ثانیه")
        return result

    return wrapper
