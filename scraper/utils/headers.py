import random
from typing import Dict, List
from fake_useragent import UserAgent

class HeadersGenerator:
    """Generate realistic HTTP headers to avoid detection"""
    
    def __init__(self):
        self.ua = UserAgent()
        
        self.accept_languages = [
            'en-US,en;q=0.9',
            'en-US,en;q=0.8',
            'en-GB,en;q=0.9',
            'en-US,en;q=0.9,es;q=0.8',
            'en-US,en;q=0.9,fr;q=0.8',
            'de-DE,de;q=0.9,en;q=0.8',
            'fr-FR,fr;q=0.9,en;q=0.8'
        ]
        
        self.accept_encodings = [
            'gzip, deflate, br',
            'gzip, deflate', 
            'gzip, deflate, br, zstd'
        ]
        
        self.accepts = [
            'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
        ]
        
        self.cache_controls = [
            'max-age=0',
            'no-cache',
            'max-age=0, no-cache'
        ]
        
        self.sec_fetch_sites = [
            'none',
            'same-origin',
            'same-site',
            'cross-site'
        ]
        
        self.sec_fetch_modes = [
            'navigate',
            'cors',
            'no-cors'
        ]
        
        self.sec_fetch_users = [
            '?1',
            '?0'
        ]
        
        self.sec_fetch_dests = [
            'document',
            'empty',
            'script',
            'style'
        ]
    
    def generate_chrome_headers(self) -> Dict[str, str]:
        """Generate Chrome-like headers"""
        headers = {
            'User-Agent': self.ua.chrome,
            'Accept': random.choice(self.accepts),
            'Accept-Language': random.choice(self.accept_languages),
            'Accept-Encoding': random.choice(self.accept_encodings),
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Add Sec-Fetch headers (Chrome 76+)
        if random.choice([True, False]):
            headers.update({
                'Sec-Fetch-Site': random.choice(self.sec_fetch_sites),
                'Sec-Fetch-Mode': random.choice(self.sec_fetch_modes),
                'Sec-Fetch-User': random.choice(self.sec_fetch_users),
                'Sec-Fetch-Dest': random.choice(self.sec_fetch_dests)
            })
        
        return headers
    
    def generate_firefox_headers(self) -> Dict[str, str]:
        """Generate Firefox-like headers"""
        return {
            'User-Agent': self.ua.firefox,
            'Accept': random.choice(self.accepts),
            'Accept-Language': random.choice(self.accept_languages),
            'Accept-Encoding': random.choice(self.accept_encodings),
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': random.choice(self.cache_controls)
        }
    
    def generate_safari_headers(self) -> Dict[str, str]:
        """Generate Safari-like headers"""
        return {
            'User-Agent': self.ua.safari,
            'Accept': random.choice(self.accepts),
            'Accept-Language': random.choice(self.accept_languages),
            'Accept-Encoding': random.choice(self.accept_encodings),
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
    
    def generate_random_headers(self) -> Dict[str, str]:
        """Generate random browser headers"""
        browser_generators = [
            self.generate_chrome_headers,
            self.generate_firefox_headers,
            self.generate_safari_headers
        ]
        
        generator = random.choice(browser_generators)
        headers = generator()
        
        # Randomly add some additional headers
        optional_headers = {
            'Cache-Control': random.choice(self.cache_controls),
            'Pragma': 'no-cache',
            'X-Requested-With': 'XMLHttpRequest'
        }
        
        for header, value in optional_headers.items():
            if random.choice([True, False]):
                headers[header] = value
        
        return headers
    
    def generate_mobile_headers(self) -> Dict[str, str]:
        """Generate mobile browser headers"""
        mobile_uas = [
            'Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.1.2 Mobile/15E148 Safari/604.1',
            'Mozilla/5.0 (Linux; Android 11; SM-G991B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36',
            'Mozilla/5.0 (Linux; Android 10; SM-A505FN) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.120 Mobile Safari/537.36'
        ]
        
        return {
            'User-Agent': random.choice(mobile_uas),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': random.choice(self.accept_languages),
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
    
    def add_referer(self, headers: Dict[str, str], referer: str) -> Dict[str, str]:
        """Add referer header"""
        headers['Referer'] = referer
        return headers
    
    def add_origin(self, headers: Dict[str, str], origin: str) -> Dict[str, str]:
        """Add origin header"""
        headers['Origin'] = origin
        return headers
    
    def randomize_header_order(self, headers: Dict[str, str]) -> Dict[str, str]:
        """Randomize header order"""
        items = list(headers.items())
        random.shuffle(items)
        return dict(items)