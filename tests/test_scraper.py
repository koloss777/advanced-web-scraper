import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from scraper.core.browser_manager import BrowserManager
from scraper.core.proxy_rotator import ProxyRotator, Proxy
from scraper.core.cloudflare_bypass import CloudflareBypass
from scraper.extractors.ecommerce import EcommerceExtractor
from scraper.storage.database import DatabaseManager

class TestBrowserManager:
    """Test browser management functionality"""
    
    @pytest.mark.asyncio
    async def test_browser_manager_initialization(self):
        """Test browser manager initialization"""
        browser_manager = BrowserManager()
        assert browser_manager.browser_type == "playwright"
        assert browser_manager.browser is None
    
    @pytest.mark.asyncio
    async def test_stealth_script_injection(self):
        """Test stealth scripts are properly injected"""
        browser_manager = BrowserManager()
        
        # Mock page object
        mock_page = AsyncMock()
        
        await browser_manager.inject_stealth_scripts(mock_page)
        
        # Verify add_init_script was called
        mock_page.add_init_script.assert_called_once()

class TestProxyRotator:
    """Test proxy rotation functionality"""
    
    def test_proxy_url_generation(self):
        """Test proxy URL generation with and without auth"""
        # Test without auth
        proxy = Proxy(protocol="http", host="127.0.0.1", port=8080)
        assert proxy.url == "http://127.0.0.1:8080"
        
        # Test with auth
        proxy_auth = Proxy(
            protocol="http", 
            host="127.0.0.1", 
            port=8080,
            username="user",
            password="pass"
        )
        assert proxy_auth.url == "http://user:pass@127.0.0.1:8080"
    
    @pytest.mark.asyncio
    async def test_proxy_testing(self):
        """Test proxy testing functionality"""
        proxy_rotator = ProxyRotator()
        proxy = Proxy(protocol="http", host="httpbin.org", port=80)
        
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = Mock()
            mock_response.status_code = 200
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
            
            result = await proxy_rotator.test_proxy(proxy)
            assert result is True
            assert proxy.speed is not None

class TestCloudflareBypass:
    """Test Cloudflare bypass functionality"""
    
    @pytest.mark.asyncio
    async def test_cloudflare_detection(self):
        """Test Cloudflare challenge detection"""
        cf_bypass = CloudflareBypass()
        
        # Mock page with Cloudflare challenge
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock()
        mock_page.query_selector = AsyncMock(return_value=Mock())  # Simulate challenge found
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.content = AsyncMock(return_value="<html>Test content</html>")
        
        result = await cf_bypass.bypass_with_browser("https://example.com", mock_page)
        
        mock_page.goto.assert_called_once()
        assert result == "<html>Test content</html>"
    
    def test_cloudscraper_fallback(self):
        """Test cloudscraper fallback method"""
        cf_bypass = CloudflareBypass()
        
        with patch.object(cf_bypass.scraper, 'get') as mock_get:
            mock_response = Mock()
            mock_response.text = "Test response"
            mock_get.return_value = mock_response
            
            result = cf_bypass.bypass_with_cloudscraper("https://example.com")
            assert result == mock_response

class TestEcommerceExtractor:
    """Test e-commerce data extraction"""
    
    @pytest.mark.asyncio
    async def test_json_ld_extraction(self):
        """Test JSON-LD structured data extraction"""
        html = """
        <html>
            <script type="application/ld+json">
            {
                "@type": "Product",
                "name": "Test Product",
                "offers": {
                    "price": "19.99",
                    "priceCurrency": "USD"
                }
            }
            </script>
        </html>
        """
        
        extractor = EcommerceExtractor()
        result = await extractor.extract_product(html, "https://example.com/product")
        
        assert result['title'] == "Test Product"
        assert 'price' in result
    
    @pytest.mark.asyncio
    async def test_price_extraction(self):
        """Test price extraction from various formats"""
        html = """
        <html>
            <div class="price">$29.99</div>
            <span class="cost">USD 19.99</span>
        </html>
        """
        
        extractor = EcommerceExtractor()
        result = await extractor.extract_product(html, "https://example.com/product")
        
        assert result['price'] is not None
        assert isinstance(result['price'], float)
    
    def test_price_parsing(self):
        """Test price parsing from text"""
        extractor = EcommerceExtractor()
        
        assert extractor.parse_price("$19.99") == 19.99
        assert extractor.parse_price("EUR 29,99") == 29.99
        assert extractor.parse_price("1,234.56") == 1234.56
        assert extractor.parse_price("invalid") is None

class TestDatabaseManager:
    """Test database operations"""
    
    def test_database_initialization(self):
        """Test database manager initialization"""
        db = DatabaseManager(database_url="sqlite:///:memory:")
        assert db.database_url == "sqlite:///:memory:"
        assert db.engine is not None
    
    def test_save_scrape_result(self):
        """Test saving scrape results"""
        db = DatabaseManager(database_url="sqlite:///:memory:")
        
        result_id = db.save_scrape_result(
            url="https://example.com",
            status="success",
            data={"title": "Test Product"},
            scrape_type="ecommerce"
        )
        
        assert result_id is not None
        
        # Verify data was saved
        results = db.get_scrape_results(url="example.com")
        assert len(results) == 1
        assert results[0]['status'] == 'success'
        assert results[0]['data']['title'] == 'Test Product'
    
    def test_proxy_status_tracking(self):
        """Test proxy status tracking"""
        db = DatabaseManager(database_url="sqlite:///:memory:")
        
        # Update proxy status
        db.update_proxy_status(
            host="127.0.0.1",
            port=8080,
            protocol="http",
            success=True,
            speed=1000
        )
        
        # Get active proxies
        proxies = db.get_active_proxies()
        assert len(proxies) == 1
        assert proxies[0]['host'] == "127.0.0.1"
        assert proxies[0]['speed'] == 1000

class TestIntegration:
    """Integration tests"""
    
    @pytest.mark.asyncio
    async def test_full_scraping_pipeline(self):
        """Test complete scraping pipeline"""
        # This would be a more comprehensive test
        # involving multiple components working together
        
        # Mock external dependencies
        with patch('scraper.core.browser_manager.async_playwright') as mock_playwright:
            mock_browser = AsyncMock()
            mock_page = AsyncMock()
            mock_page.content.return_value = """
            <html>
                <title>Test Product</title>
                <div class="price">$19.99</div>
            </html>
            """
            
            mock_browser.new_context.return_value.__aenter__.return_value.new_page.return_value = mock_page
            mock_playwright.return_value.start.return_value.chromium.launch.return_value = mock_browser
            
            browser_manager = BrowserManager()
            extractor = EcommerceExtractor()
            
            # Simulate scraping process
            browser = await browser_manager.create_playwright_browser()
            page = await browser_manager.create_stealth_page()
            html = await page.content()
            result = await extractor.extract_product(html, "https://example.com/product")
            
            assert 'title' in result
            assert 'price' in result

# Fixtures for testing
@pytest.fixture
def sample_ecommerce_html():
    """Sample e-commerce HTML for testing"""
    return """
    <html>
        <head>
            <title>Test Product - Online Store</title>
            <script type="application/ld+json">
            {
                "@type": "Product",
                "name": "Test Product",
                "description": "A great test product",
                "offers": {
                    "price": "29.99",
                    "priceCurrency": "USD",
                    "availability": "https://schema.org/InStock"
                },
                "aggregateRating": {
                    "ratingValue": "4.5",
                    "reviewCount": "123"
                }
            }
            </script>
        </head>
        <body>
            <h1>Test Product</h1>
            <div class="price">$29.99</div>
            <div class="description">A great test product for testing</div>
            <img src="/product-image.jpg" alt="Product Image">
        </body>
    </html>
    """

@pytest.fixture
def sample_proxy_list():
    """Sample proxy list for testing"""
    return [
        Proxy(protocol="http", host="proxy1.example.com", port=8080),
        Proxy(protocol="http", host="proxy2.example.com", port=3128, username="user", password="pass"),
        Proxy(protocol="socks5", host="proxy3.example.com", port=1080)
    ]

if __name__ == "__main__":
    pytest.main([__file__])