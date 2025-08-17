"""Core modules for web scraping functionality"""

from .browser_manager import BrowserManager
from .proxy_rotator import ProxyRotator, Proxy
from .cloudflare_bypass import CloudflareBypass
from .captcha_solver import CaptchaSolver

__all__ = [
    "BrowserManager",
    "ProxyRotator",
    "Proxy",
    "CloudflareBypass", 
    "CaptchaSolver"
]