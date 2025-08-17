"""Advanced Web Scraper with Anti-Detection System"""

__version__ = "1.0.0"
__author__ = "Advanced Web Scraper Team"
__email__ = "info@webscraper.com"

from .core.browser_manager import BrowserManager
from .core.proxy_rotator import ProxyRotator
from .core.cloudflare_bypass import CloudflareBypass
from .core.captcha_solver import CaptchaSolver

__all__ = [
    "BrowserManager",
    "ProxyRotator", 
    "CloudflareBypass",
    "CaptchaSolver"
]