import random
import asyncio
from typing import List, Dict, Optional
from dataclasses import dataclass
import httpx
from proxyscrape import create_collector
import logging

logger = logging.getLogger(__name__)

@dataclass
class Proxy:
    protocol: str
    host: str
    port: int
    username: Optional[str] = None
    password: Optional[str] = None
    country: Optional[str] = None
    speed: Optional[float] = None
    last_used: Optional[float] = None
    failures: int = 0
    
    @property
    def url(self) -> str:
        if self.username and self.password:
            return f"{self.protocol}://{self.username}:{self.password}@{self.host}:{self.port}"
        return f"{self.protocol}://{self.host}:{self.port}"
    
    def to_dict(self) -> Dict:
        """Convert proxy to dictionary format"""
        return {
            'protocol': self.protocol,
            'host': self.host,
            'port': self.port,
            'username': self.username,
            'password': self.password
        }

class ProxyRotator:
    """Intelligent proxy rotation with health checking"""
    
    def __init__(self, proxy_sources: List[str] = None):
        self.proxies: List[Proxy] = []
        self.proxy_sources = proxy_sources or []
        self.current_index = 0
        self.lock = asyncio.Lock()
        
    async def initialize(self):
        """Load proxies from various sources"""
        # Load from ProxyScrape
        await self.load_free_proxies()
        
        # Load from custom sources
        for source in self.proxy_sources:
            await self.load_from_source(source)
        
        # Test all proxies
        await self.test_all_proxies()
        
        logger.info(f"Initialized with {len(self.proxies)} working proxies")
    
    async def load_free_proxies(self):
        """Load free proxies from ProxyScrape"""
        try:
            collector = create_collector('my-collector', ['http', 'socks5'])
            proxy_list = collector.get_proxies()
            
            for proxy in proxy_list:
                self.proxies.append(Proxy(
                    protocol=proxy.protocol,
                    host=proxy.host,
                    port=proxy.port,
                    country=proxy.country
                ))
        except Exception as e:
            logger.error(f"Failed to load free proxies: {e}")
    
    async def load_from_source(self, source: str):
        """Load proxies from custom source"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(source)
                lines = response.text.strip().split('\n')
                
                for line in lines:
                    if ':' in line:
                        parts = line.strip().split(':')
                        if len(parts) >= 2:
                            self.proxies.append(Proxy(
                                protocol='http',
                                host=parts[0],
                                port=int(parts[1]),
                                username=parts[2] if len(parts) > 2 else None,
                                password=parts[3] if len(parts) > 3 else None
                            ))
        except Exception as e:
            logger.error(f"Failed to load proxies from {source}: {e}")
    
    async def test_proxy(self, proxy: Proxy) -> bool:
        """Test if proxy is working"""
        test_urls = [
            'http://httpbin.org/ip',
            'http://api.ipify.org',
            'http://checkip.amazonaws.com'
        ]
        
        async with httpx.AsyncClient(proxies=proxy.url, timeout=10) as client:
            for url in test_urls:
                try:
                    start_time = asyncio.get_event_loop().time()
                    response = await client.get(url)
                    
                    if response.status_code == 200:
                        proxy.speed = asyncio.get_event_loop().time() - start_time
                        return True
                        
                except Exception:
                    continue
        
        return False
    
    async def test_all_proxies(self):
        """Test all proxies concurrently"""
        tasks = [self.test_proxy(proxy) for proxy in self.proxies]
        results = await asyncio.gather(*tasks)
        
        # Keep only working proxies
        self.proxies = [
            proxy for proxy, working in zip(self.proxies, results) if working
        ]
        
        # Sort by speed
        self.proxies.sort(key=lambda p: p.speed or float('inf'))
    
    async def get_proxy(self) -> Optional[Proxy]:
        """Get next proxy in rotation"""
        async with self.lock:
            if not self.proxies:
                return None
            
            # Weighted selection based on speed and failures
            weights = []
            for proxy in self.proxies:
                weight = 1.0 / (1 + proxy.failures)
                if proxy.speed:
                    weight *= (1.0 / proxy.speed)
                weights.append(weight)
            
            proxy = random.choices(self.proxies, weights=weights)[0]
            proxy.last_used = asyncio.get_event_loop().time()
            
            return proxy
    
    async def mark_proxy_failed(self, proxy: Proxy):
        """Mark proxy as failed"""
        proxy.failures += 1
        
        # Remove if too many failures
        if proxy.failures > 5:
            async with self.lock:
                if proxy in self.proxies:
                    self.proxies.remove(proxy)
                    logger.warning(f"Removed failed proxy: {proxy.host}")
    
    async def mark_proxy_success(self, proxy: Proxy):
        """Mark proxy as successful"""
        proxy.failures = max(0, proxy.failures - 1)