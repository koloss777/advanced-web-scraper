import base64
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel, HttpUrl
from typing import List, Optional, Dict, Any
import asyncio
import httpx
from bs4 import BeautifulSoup
from ..core.browser_manager import BrowserManager
from ..core.proxy_rotator import ProxyRotator
from ..core.cloudflare_bypass import CloudflareBypass
from ..extractors.ecommerce import EcommerceExtractor

app = FastAPI(title="Advanced Web Scraper API", version="1.0.0")

# Initialize components
browser_manager = BrowserManager()
proxy_rotator = ProxyRotator()
cf_bypass = CloudflareBypass()

class ScrapeRequest(BaseModel):
    url: HttpUrl
    use_proxy: bool = True
    bypass_cloudflare: bool = True
    extract_type: str = "auto"  # auto, ecommerce, article, social
    javascript_render: bool = True
    wait_for: Optional[str] = None  # CSS selector to wait for
    screenshot: bool = False

class ScrapeResponse(BaseModel):
    success: bool
    data: Optional[Dict[str, Any]] = None
    screenshot: Optional[str] = None
    error: Optional[str] = None

@app.on_event("startup")
async def startup():
    """Initialize proxy rotator on startup"""
    await proxy_rotator.initialize()

@app.post("/scrape", response_model=ScrapeResponse)
async def scrape(request: ScrapeRequest, background_tasks: BackgroundTasks):
    """Scrape a URL with anti-detection measures"""
    try:
        proxy = None
        if request.use_proxy:
            proxy = await proxy_rotator.get_proxy()
        
        if request.javascript_render:
            # Use browser for JS-heavy sites
            browser = await browser_manager.create_playwright_browser(
                proxy=proxy.to_dict() if proxy else None
            )
            page = await browser_manager.create_stealth_page()
            
            if request.bypass_cloudflare:
                html = await cf_bypass.bypass_with_browser(str(request.url), page)
            else:
                await page.goto(str(request.url))
                if request.wait_for:
                    await page.wait_for_selector(request.wait_for)
                html = await page.content()
            
            screenshot_b64 = None
            if request.screenshot:
                screenshot = await page.screenshot(full_page=True)
                screenshot_b64 = base64.b64encode(screenshot).decode()
            
            await page.close()
            
        else:
            # Use HTTP client for simple sites
            if request.bypass_cloudflare:
                response = cf_bypass.bypass_with_cloudscraper(
                    str(request.url),
                    proxies={'http': proxy.url, 'https': proxy.url} if proxy else None
                )
                html = response.text
            else:
                async with httpx.AsyncClient(proxies=proxy.url if proxy else None) as client:
                    response = await client.get(str(request.url))
                    html = response.text
        
        # Extract data based on type
        if request.extract_type == "ecommerce":
            extractor = EcommerceExtractor()
            data = await extractor.extract_product(html, str(request.url))
        else:
            # Basic extraction
            soup = BeautifulSoup(html, 'lxml')
            data = {
                'title': soup.title.string if soup.title else None,
                'text': soup.get_text()[:1000],
                'links': [a.get('href') for a in soup.find_all('a', href=True)][:20]
            }
        
        # Mark proxy as successful
        if proxy:
            background_tasks.add_task(proxy_rotator.mark_proxy_success, proxy)
        
        return ScrapeResponse(
            success=True,
            data=data,
            screenshot=screenshot_b64 if request.screenshot else None
        )
        
    except Exception as e:
        # Mark proxy as failed
        if proxy:
            background_tasks.add_task(proxy_rotator.mark_proxy_failed, proxy)
        
        return ScrapeResponse(
            success=False,
            error=str(e)
        )

@app.post("/batch-scrape")
async def batch_scrape(urls: List[HttpUrl], settings: ScrapeRequest):
    """Scrape multiple URLs concurrently"""
    tasks = []
    for url in urls[:50]:  # Limit to 50 URLs
        settings_copy = settings.copy()
        settings_copy.url = url
        tasks.append(scrape(settings_copy, BackgroundTasks()))
    
    results = await asyncio.gather(*tasks)
    return results

@app.get("/proxies/status")
async def proxy_status():
    """Get proxy pool status"""
    if not proxy_rotator.proxies:
        return {
            'total_proxies': 0,
            'countries': [],
            'average_speed': 0
        }
    
    return {
        'total_proxies': len(proxy_rotator.proxies),
        'countries': list(set(p.country for p in proxy_rotator.proxies if p.country)),
        'average_speed': sum(p.speed for p in proxy_rotator.proxies if p.speed) / len(proxy_rotator.proxies) if proxy_rotator.proxies else 0
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "Advanced Web Scraper"}

@app.get("/")
async def root():
    """Root endpoint with API info"""
    return {
        "message": "Advanced Web Scraper API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }