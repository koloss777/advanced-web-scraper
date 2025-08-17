import re
from typing import Dict, List, Any, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import logging

logger = logging.getLogger(__name__)

class BaseExtractor:
    """Base class for data extractors"""
    
    def __init__(self):
        self.soup = None
        self.url = None
    
    def extract_title(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract page title"""
        # Try various title selectors
        selectors = [
            'h1',
            'title',
            '[property="og:title"]',
            '[name="title"]',
            '.title',
            '.page-title'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                if selector == '[property="og:title"]' or selector == '[name="title"]':
                    return element.get('content')
                else:
                    return element.get_text(strip=True)
        
        return None
    
    def extract_description(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract page description"""
        # Try meta description first
        meta_desc = soup.select_one('[name="description"]')
        if meta_desc:
            return meta_desc.get('content')
        
        # Try Open Graph description
        og_desc = soup.select_one('[property="og:description"]')
        if og_desc:
            return og_desc.get('content')
        
        # Try to find first paragraph
        first_p = soup.select_one('p')
        if first_p:
            text = first_p.get_text(strip=True)
            if len(text) > 50:
                return text[:500]
        
        return None
    
    def extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract images from page"""
        images = []
        
        for img in soup.find_all('img'):
            src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
            if src:
                # Convert relative URLs to absolute
                if not src.startswith('http'):
                    src = urljoin(base_url, src)
                images.append(src)
        
        return images
    
    def extract_links(self, soup: BeautifulSoup, base_url: str) -> List[Dict[str, str]]:
        """Extract links from page"""
        links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href']
            text = link.get_text(strip=True)
            
            # Convert relative URLs to absolute
            if not href.startswith('http'):
                href = urljoin(base_url, href)
            
            links.append({
                'url': href,
                'text': text
            })
        
        return links
    
    def extract_currency(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract currency from page"""
        # Common currency patterns
        currency_patterns = {
            r'\$': 'USD',
            r'€': 'EUR',
            r'£': 'GBP',
            r'¥': 'JPY',
            r'₽': 'RUB'
        }
        
        page_text = soup.get_text()
        
        for pattern, currency in currency_patterns.items():
            if re.search(pattern, page_text):
                return currency
        
        return 'USD'  # Default
    
    def extract_availability(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract availability status"""
        availability_selectors = [
            '[itemprop="availability"]',
            '.availability',
            '.stock-status',
            '[class*="stock"]'
        ]
        
        for selector in availability_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True).lower()
                if 'in stock' in text or 'available' in text:
                    return 'InStock'
                elif 'out of stock' in text or 'unavailable' in text:
                    return 'OutOfStock'
        
        return None
    
    def extract_rating(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract rating from page"""
        rating_selectors = [
            '[itemprop="ratingValue"]',
            '.rating-value',
            '.stars',
            '[class*="rating"]'
        ]
        
        for selector in rating_selectors:
            element = soup.select_one(selector)
            if element:
                # Try to get rating from content attribute
                rating = element.get('content')
                if not rating:
                    rating = element.get_text(strip=True)
                
                # Extract number from text
                match = re.search(r'(\d+(?:\.\d+)?)', rating)
                if match:
                    try:
                        return float(match.group(1))
                    except ValueError:
                        continue
        
        return None
    
    def extract_reviews_count(self, soup: BeautifulSoup) -> Optional[int]:
        """Extract number of reviews"""
        reviews_selectors = [
            '[itemprop="reviewCount"]',
            '.reviews-count',
            '.review-count',
            '[class*="review"]'
        ]
        
        for selector in reviews_selectors:
            element = soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                # Extract number from text
                match = re.search(r'(\d+)', text)
                if match:
                    try:
                        return int(match.group(1))
                    except ValueError:
                        continue
        
        return None
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters
        text = re.sub(r'[^\w\s\-.,!?():]', '', text)
        
        return text.strip()