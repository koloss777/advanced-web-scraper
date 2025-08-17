import asyncio
import random
from typing import Callable, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
import logging

logger = logging.getLogger(__name__)

class RetryManager:
    """Advanced retry manager with exponential backoff and jitter"""
    
    def __init__(self, max_attempts: int = 3, base_delay: float = 1.0, max_delay: float = 60.0):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    async def retry_async(self, 
                         func: Callable,
                         *args,
                         exceptions: tuple = (Exception,),
                         backoff_factor: float = 2.0,
                         jitter: bool = True,
                         **kwargs) -> Any:
        """Retry async function with exponential backoff"""
        
        for attempt in range(self.max_attempts):
            try:
                result = await func(*args, **kwargs)
                return result
                
            except exceptions as e:
                if attempt == self.max_attempts - 1:
                    logger.error(f"Max attempts ({self.max_attempts}) reached for {func.__name__}: {e}")
                    raise e
                
                delay = min(self.base_delay * (backoff_factor ** attempt), self.max_delay)
                
                if jitter:
                    delay *= (0.5 + random.random())
                
                logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}. Retrying in {delay:.2f}s")
                await asyncio.sleep(delay)
    
    def retry_sync(self,
                   func: Callable,
                   *args,
                   exceptions: tuple = (Exception,),
                   backoff_factor: float = 2.0,
                   jitter: bool = True,
                   **kwargs) -> Any:
        """Retry sync function with exponential backoff"""
        
        for attempt in range(self.max_attempts):
            try:
                result = func(*args, **kwargs)
                return result
                
            except exceptions as e:
                if attempt == self.max_attempts - 1:
                    logger.error(f"Max attempts ({self.max_attempts}) reached for {func.__name__}: {e}")
                    raise e
                
                delay = min(self.base_delay * (backoff_factor ** attempt), self.max_delay)
                
                if jitter:
                    delay *= (0.5 + random.random())
                
                logger.warning(f"Attempt {attempt + 1} failed for {func.__name__}: {e}. Retrying in {delay:.2f}s")
                import time
                time.sleep(delay)

# Predefined retry decorators
def retry_on_http_errors(max_attempts: int = 3):
    """Retry decorator for HTTP errors"""
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((ConnectionError, TimeoutError))
    )

def retry_on_network_errors(max_attempts: int = 5):
    """Retry decorator for network errors"""
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((ConnectionError, TimeoutError, OSError))
    )

def retry_on_rate_limit(max_attempts: int = 10):
    """Retry decorator for rate limiting (429 errors)"""
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=2, min=60, max=300)  # Start with 1min, max 5min
    )