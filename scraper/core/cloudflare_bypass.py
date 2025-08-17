import asyncio
import time
import random
import httpx
import cloudscraper
from curl_cffi import requests as curl_requests
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

class CloudflareBypass:
    """Multiple methods to bypass Cloudflare protection"""
    
    def __init__(self):
        self.scraper = cloudscraper.create_scraper()
        
    async def bypass_with_browser(self, url: str, page) -> str:
        """Bypass using browser automation"""
        await page.goto(url, wait_until='networkidle')
        
        # Wait for Cloudflare challenge
        cloudflare_selectors = [
            'div.cf-browser-verification',
            '#cf-content',
            'div.cf-im-under-attack',
            '[data-ray]'
        ]
        
        for selector in cloudflare_selectors:
            if await page.query_selector(selector):
                logger.info(f"Cloudflare challenge detected at {url}")
                
                # Wait for automatic solve
                await asyncio.sleep(5)
                
                # Check if we need to click "Verify you are human"
                verify_button = await page.query_selector('input[type="button"][value*="Verify"]')
                if verify_button:
                    await verify_button.click()
                    await asyncio.sleep(3)
                
                # Wait for redirect
                await page.wait_for_load_state('networkidle')
                break
        
        return await page.content()
    
    def bypass_with_cloudscraper(self, url: str, **kwargs) -> httpx.Response:
        """Use cloudscraper library"""
        return self.scraper.get(url, **kwargs)
    
    async def bypass_with_curl_cffi(self, url: str, proxy: Optional[str] = None) -> str:
        """Use curl-cffi to impersonate browsers"""
        # Impersonate different browsers
        browsers = ['chrome110', 'firefox110', 'safari15_5']
        
        for browser in browsers:
            try:
                response = curl_requests.get(
                    url,
                    impersonate=browser,
                    proxies={'http': proxy, 'https': proxy} if proxy else None,
                    timeout=30
                )
                
                if response.status_code == 200:
                    return response.text
                    
            except Exception as e:
                logger.warning(f"Failed with {browser}: {e}")
                continue
        
        raise Exception("All bypass methods failed")
    
    async def solve_challenge(self, page) -> bool:
        """Solve Cloudflare Interactive Challenge"""
        try:
            # Wait for challenge iframe
            challenge_frame = await page.wait_for_selector(
                'iframe[src*="challenges.cloudflare.com"]',
                timeout=10000
            )
            
            if challenge_frame:
                frame = await challenge_frame.content_frame()
                
                # Look for checkbox
                checkbox = await frame.wait_for_selector(
                    'input[type="checkbox"]',
                    timeout=5000
                )
                
                if checkbox:
                    # Human-like delay
                    await asyncio.sleep(random.uniform(1, 3))
                    await checkbox.click()
                    
                    # Wait for verification
                    await asyncio.sleep(5)
                    return True
                    
        except Exception as e:
            logger.error(f"Challenge solve failed: {e}")
            
        return False