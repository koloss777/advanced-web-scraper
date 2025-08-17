import asyncio
from typing import Dict, List, Any, Optional
from celery import Task
from .celery_app import celery_app
from scraper.core.browser_manager import BrowserManager
from scraper.core.proxy_rotator import ProxyRotator
from scraper.core.cloudflare_bypass import CloudflareBypass
from scraper.extractors.ecommerce import EcommerceExtractor
from scraper.extractors.social_media import SocialMediaExtractor
import logging

logger = logging.getLogger(__name__)

class AsyncTask(Task):
    """Base task class for async operations"""
    
    def __call__(self, *args, **kwargs):
        """Override call to run async functions"""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(self.run_async(*args, **kwargs))
        finally:
            loop.close()
    
    async def run_async(self, *args, **kwargs):
        """Override this method in subclasses"""
        raise NotImplementedError

@celery_app.task(base=AsyncTask, bind=True, max_retries=3)
async def scrape_task(self, url: str, options: Dict[str, Any] = None) -> Dict[str, Any]:
    """Async scraping task"""
    if options is None:
        options = {}
    
    try:
        # Initialize components
        browser_manager = BrowserManager()
        proxy_rotator = ProxyRotator()
        cf_bypass = CloudflareBypass()
        
        # Initialize proxy rotator
        await proxy_rotator.initialize()
        
        proxy = None
        if options.get('use_proxy', True):
            proxy = await proxy_rotator.get_proxy()
        
        # Scrape with browser
        if options.get('javascript_render', True):
            browser = await browser_manager.create_playwright_browser(
                proxy=proxy.to_dict() if proxy else None
            )
            page = await browser_manager.create_stealth_page()
            
            if options.get('bypass_cloudflare', True):
                html = await cf_bypass.bypass_with_browser(url, page)
            else:
                await page.goto(url)
                if options.get('wait_for'):
                    await page.wait_for_selector(options['wait_for'])
                html = await page.content()
            
            await page.close()
            await browser_manager.close()
        else:
            # Use HTTP client
            if options.get('bypass_cloudflare', True):
                response = cf_bypass.bypass_with_cloudscraper(
                    url,
                    proxies={'http': proxy.url, 'https': proxy.url} if proxy else None
                )
                html = response.text
            else:
                import httpx
                async with httpx.AsyncClient(proxies=proxy.url if proxy else None) as client:
                    response = await client.get(url)
                    html = response.text
        
        # Extract data
        extract_type = options.get('extract_type', 'auto')
        
        if extract_type == 'ecommerce':
            extractor = EcommerceExtractor()
            data = await extractor.extract_product(html, url)
        elif extract_type == 'social':
            extractor = SocialMediaExtractor()
            platform = options.get('platform', 'auto')
            data = await extractor.extract_social_post(html, url, platform)
        else:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'lxml')
            data = {
                'title': soup.title.string if soup.title else None,
                'text': soup.get_text()[:1000],
                'links': [a.get('href') for a in soup.find_all('a', href=True)][:20]
            }
        
        # Mark proxy as successful
        if proxy:
            await proxy_rotator.mark_proxy_success(proxy)
        
        return {
            'success': True,
            'url': url,
            'data': data,
            'task_id': self.request.id
        }
        
    except Exception as e:
        # Mark proxy as failed
        if proxy:
            await proxy_rotator.mark_proxy_failed(proxy)
        
        logger.error(f"Scraping task failed for {url}: {e}")
        
        # Retry logic
        if self.request.retries < self.max_retries:
            countdown = 2 ** self.request.retries  # Exponential backoff
            raise self.retry(countdown=countdown, exc=e)
        
        return {
            'success': False,
            'url': url,
            'error': str(e),
            'task_id': self.request.id
        }

@celery_app.task(base=AsyncTask, bind=True, max_retries=2)
async def batch_scrape_task(self, urls: List[str], options: Dict[str, Any] = None) -> List[Dict[str, Any]]:
    """Batch scraping task"""
    if options is None:
        options = {}
    
    results = []
    
    # Limit concurrent tasks
    semaphore = asyncio.Semaphore(options.get('max_concurrent', 5))
    
    async def scrape_single(url: str):
        async with semaphore:
            try:
                # Call the scrape task function directly (not as Celery task)
                result = await scrape_task.run_async(scrape_task, url, options)
                return result
            except Exception as e:
                return {
                    'success': False,
                    'url': url,
                    'error': str(e)
                }
    
    # Execute all scraping tasks concurrently
    tasks = [scrape_single(url) for url in urls[:50]]  # Limit to 50 URLs
    results = await asyncio.gather(*tasks)
    
    return {
        'success': True,
        'total_urls': len(urls),
        'results': results,
        'task_id': self.request.id
    }

@celery_app.task(bind=True)
def process_results(self, results: List[Dict[str, Any]], storage_options: Dict[str, Any] = None):
    """Process and store scraping results"""
    if storage_options is None:
        storage_options = {}
    
    try:
        processed_count = 0
        
        for result in results:
            if result.get('success'):
                # Process successful results
                data = result.get('data', {})
                
                # Add metadata
                data['scraped_at'] = result.get('timestamp')
                data['source_url'] = result.get('url')
                
                # Store in database if configured
                if storage_options.get('database'):
                    # TODO: Implement database storage
                    pass
                
                # Upload to S3 if configured
                if storage_options.get('s3'):
                    # TODO: Implement S3 upload
                    pass
                
                processed_count += 1
        
        return {
            'success': True,
            'processed_count': processed_count,
            'total_results': len(results),
            'task_id': self.request.id
        }
        
    except Exception as e:
        logger.error(f"Result processing failed: {e}")
        return {
            'success': False,
            'error': str(e),
            'task_id': self.request.id
        }

@celery_app.task
def health_check():
    """Health check task for monitoring"""
    return {
        'status': 'healthy',
        'worker_id': celery_app.control.inspect().active(),
        'timestamp': '2024-01-01T00:00:00Z'  # Would use real timestamp
    }