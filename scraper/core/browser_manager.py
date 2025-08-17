import asyncio
import random
from typing import Optional, Dict, Any
from playwright.async_api import async_playwright, Browser, Page
from selenium import webdriver
from selenium_stealth import stealth
import undetected_chromedriver as uc
from fake_useragent import UserAgent
import logging

logger = logging.getLogger(__name__)

class BrowserManager:
    """Manages browser instances with anti-detection features"""
    
    def __init__(self, browser_type: str = "playwright"):
        self.browser_type = browser_type
        self.ua = UserAgent()
        self.browser: Optional[Browser] = None
        self.playwright = None
        
    async def create_playwright_browser(self, proxy: Optional[Dict] = None):
        """Create stealth Playwright browser"""
        self.playwright = await async_playwright().start()
        
        launch_options = {
            'headless': False,  # Run in headful mode for better detection evasion
            'args': [
                '--disable-blink-features=AutomationControlled',
                '--disable-dev-shm-usage',
                '--no-sandbox',
                '--disable-web-security',
                '--disable-features=IsolateOrigins,site-per-process',
                '--start-maximized',
                f'--user-agent={self.ua.random}',
            ]
        }
        
        if proxy:
            launch_options['proxy'] = {
                'server': f"{proxy['protocol']}://{proxy['host']}:{proxy['port']}",
                'username': proxy.get('username'),
                'password': proxy.get('password')
            }
        
        # Randomize browser choice
        browser_choice = random.choice(['chromium', 'firefox', 'webkit'])
        
        if browser_choice == 'chromium':
            self.browser = await self.playwright.chromium.launch(**launch_options)
        elif browser_choice == 'firefox':
            self.browser = await self.playwright.firefox.launch(**launch_options)
        else:
            self.browser = await self.playwright.webkit.launch(**launch_options)
        
        return self.browser
    
    async def create_stealth_page(self) -> Page:
        """Create a new page with stealth settings"""
        if not self.browser:
            await self.create_playwright_browser()
        
        context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            locale='en-US',
            timezone_id='America/New_York',
            permissions=['geolocation'],
            geolocation={'latitude': 40.7128, 'longitude': -74.0060},
            color_scheme='light',
            user_agent=self.ua.random,
            extra_http_headers={
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            }
        )
        
        page = await context.new_page()
        
        # Inject stealth scripts
        await self.inject_stealth_scripts(page)
        
        # Add random mouse movements and scrolling
        asyncio.create_task(self.human_behavior_simulation(page))
        
        return page
    
    async def inject_stealth_scripts(self, page: Page):
        """Inject JavaScript to evade detection"""
        stealth_js = """
        // Override navigator properties
        Object.defineProperty(navigator, 'webdriver', {
            get: () => undefined
        });
        
        // Override chrome property
        Object.defineProperty(window, 'chrome', {
            runtime: {},
        });
        
        // Override permissions
        const originalQuery = window.navigator.permissions.query;
        window.navigator.permissions.query = (parameters) => (
            parameters.name === 'notifications' ?
                Promise.resolve({ state: Notification.permission }) :
                originalQuery(parameters)
        );
        
        // Override plugins
        Object.defineProperty(navigator, 'plugins', {
            get: () => [1, 2, 3, 4, 5],
        });
        
        // Override languages
        Object.defineProperty(navigator, 'languages', {
            get: () => ['en-US', 'en'],
        });
        
        // Canvas fingerprint protection
        const getImageData = CanvasRenderingContext2D.prototype.getImageData;
        CanvasRenderingContext2D.prototype.getImageData = function(sx, sy, sw, sh) {
            const imageData = getImageData.call(this, sx, sy, sw, sh);
            for (let i = 0; i < imageData.data.length; i += 4) {
                imageData.data[i] = imageData.data[i] ^ Math.floor(Math.random() * 2);
                imageData.data[i+1] = imageData.data[i+1] ^ Math.floor(Math.random() * 2);
                imageData.data[i+2] = imageData.data[i+2] ^ Math.floor(Math.random() * 2);
            }
            return imageData;
        };
        """
        
        await page.add_init_script(stealth_js)
    
    async def human_behavior_simulation(self, page: Page):
        """Simulate human-like behavior"""
        while True:
            try:
                # Random mouse movements
                await page.mouse.move(
                    random.randint(100, 1000),
                    random.randint(100, 700)
                )
                
                # Random scrolling
                await page.evaluate('window.scrollBy(0, Math.random() * 100)')
                
                # Random delays
                await asyncio.sleep(random.uniform(2, 5))
                
            except Exception:
                break
    
    def create_undetected_chrome(self, proxy: Optional[str] = None) -> uc.Chrome:
        """Create undetected Chrome instance"""
        options = uc.ChromeOptions()
        
        # Anti-detection options
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-gpu')
        options.add_argument(f'--user-agent={self.ua.random}')
        
        # Random window size
        width = random.randint(1024, 1920)
        height = random.randint(768, 1080)
        options.add_argument(f'--window-size={width},{height}')
        
        # Proxy configuration
        if proxy:
            options.add_argument(f'--proxy-server={proxy}')
        
        # Random user profile
        options.add_argument(f'--user-data-dir=/tmp/chrome_profile_{random.randint(1000, 9999)}')
        
        driver = uc.Chrome(options=options, version_main=120)
        
        # Apply stealth settings
        stealth(driver,
                languages=["en-US", "en"],
                vendor="Google Inc.",
                platform="Win32",
                webgl_vendor="Intel Inc.",
                renderer="Intel Iris OpenGL Engine",
                fix_hairline=True)
        
        return driver
    
    async def close(self):
        """Clean up browser resources"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()