from typing import Dict, List, Any, Optional
from bs4 import BeautifulSoup
import json
import re
from urllib.parse import urljoin
from .base import BaseExtractor

class EcommerceExtractor(BaseExtractor):
    """Extract data from e-commerce sites"""
    
    async def extract_product(self, html: str, url: str) -> Dict[str, Any]:
        """Extract product information"""
        soup = BeautifulSoup(html, 'lxml')
        
        # Try to find JSON-LD structured data first
        json_ld = self.extract_json_ld(soup)
        if json_ld:
            return self.parse_product_json_ld(json_ld)
        
        # Fallback to manual extraction
        product = {
            'url': url,
            'title': self.extract_title(soup),
            'price': self.extract_price(soup),
            'currency': self.extract_currency(soup),
            'description': self.extract_description(soup),
            'images': self.extract_images(soup, url),
            'availability': self.extract_availability(soup),
            'rating': self.extract_rating(soup),
            'reviews_count': self.extract_reviews_count(soup),
            'specifications': self.extract_specifications(soup),
            'variations': self.extract_variations(soup)
        }
        
        return {k: v for k, v in product.items() if v is not None}
    
    def extract_json_ld(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract JSON-LD structured data"""
        scripts = soup.find_all('script', type='application/ld+json')
        
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and data.get('@type') == 'Product':
                    return data
                elif isinstance(data, list):
                    for item in data:
                        if item.get('@type') == 'Product':
                            return item
            except json.JSONDecodeError:
                continue
        
        return None
    
    def parse_product_json_ld(self, data: Dict) -> Dict[str, Any]:
        """Parse product data from JSON-LD"""
        product = {
            'title': data.get('name'),
            'description': data.get('description'),
            'brand': data.get('brand', {}).get('name') if isinstance(data.get('brand'), dict) else data.get('brand'),
            'sku': data.get('sku'),
            'mpn': data.get('mpn'),
            'gtin': data.get('gtin'),
        }
        
        # Extract offers
        offers = data.get('offers', {})
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        
        if offers:
            product['price'] = self.parse_price(offers.get('price'))
            product['currency'] = offers.get('priceCurrency')
            product['availability'] = offers.get('availability', '').split('/')[-1]
        
        # Extract aggregated rating
        rating = data.get('aggregateRating', {})
        if rating:
            product['rating'] = float(rating.get('ratingValue', 0))
            product['reviews_count'] = int(rating.get('reviewCount', 0))
        
        # Extract images
        images = data.get('image', [])
        if isinstance(images, str):
            images = [images]
        product['images'] = images
        
        return {k: v for k, v in product.items() if v is not None}
    
    def extract_price(self, soup: BeautifulSoup) -> Optional[float]:
        """Extract product price"""
        price_patterns = [
            r'\$[\d,]+\.?\d*',
            r'[\d,]+\.?\d*\s*(?:USD|EUR|GBP)',
            r'(?:Price|Cost):\s*[\d,]+\.?\d*'
        ]
        
        # Common price selectors
        selectors = [
            '[itemprop="price"]',
            '.price',
            '.product-price',
            '[class*="price"]',
            '[data-price]',
            '.cost',
            'span[class*="Price"]',
            '.price-current',
            '.current-price',
            '.sale-price'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                text = element.get_text(strip=True)
                price = self.parse_price_from_text(text, price_patterns)
                if price:
                    return price
        
        return None
    
    def parse_price_from_text(self, text: str, patterns: List[str]) -> Optional[float]:
        """Parse price from text using patterns"""
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                price_str = re.sub(r'[^\d.]', '', match.group())
                try:
                    return float(price_str)
                except ValueError:
                    continue
        return None
    
    def parse_price(self, price_str: str) -> Optional[float]:
        """Parse price from string"""
        if not price_str:
            return None
        
        # Remove non-numeric characters except decimal point
        price_clean = re.sub(r'[^\d.]', '', str(price_str))
        
        try:
            return float(price_clean)
        except ValueError:
            return None
    
    def extract_images(self, soup: BeautifulSoup, base_url: str) -> List[str]:
        """Extract product images"""
        images = []
        
        # Common image selectors
        selectors = [
            'img[itemprop="image"]',
            '.product-image img',
            '.gallery img',
            '[class*="product"] img',
            '.slider img',
            'picture img',
            '.product-photos img',
            '.item-photo img'
        ]
        
        for selector in selectors:
            for img in soup.select(selector):
                src = img.get('src') or img.get('data-src') or img.get('data-lazy-src')
                if src:
                    # Convert relative URLs to absolute
                    if not src.startswith('http'):
                        src = urljoin(base_url, src)
                    images.append(src)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_images = []
        for img in images:
            if img not in seen:
                seen.add(img)
                unique_images.append(img)
        
        return unique_images[:10]  # Limit to 10 images
    
    def extract_specifications(self, soup: BeautifulSoup) -> Dict[str, str]:
        """Extract product specifications"""
        specs = {}
        
        # Common specification selectors
        spec_selectors = [
            '.specifications table tr',
            '.product-specs table tr',
            '.attributes table tr',
            '.details table tr'
        ]
        
        for selector in spec_selectors:
            for row in soup.select(selector):
                cells = row.find_all(['td', 'th'])
                if len(cells) >= 2:
                    key = cells[0].get_text(strip=True)
                    value = cells[1].get_text(strip=True)
                    if key and value:
                        specs[key] = value
        
        # Try list-based specifications
        spec_list_selectors = [
            '.specifications li',
            '.product-specs li',
            '.attributes li'
        ]
        
        for selector in spec_list_selectors:
            for item in soup.select(selector):
                text = item.get_text(strip=True)
                if ':' in text:
                    key, value = text.split(':', 1)
                    specs[key.strip()] = value.strip()
        
        return specs
    
    def extract_variations(self, soup: BeautifulSoup) -> List[Dict[str, Any]]:
        """Extract product variations (size, color, etc.)"""
        variations = []
        
        # Common variation selectors
        variation_selectors = [
            '.product-options select option',
            '.variations select option',
            '.product-variants select option'
        ]
        
        for selector in variation_selectors:
            options = soup.select(selector)
            if options:
                variation_type = 'option'
                # Try to determine variation type from parent element
                parent = options[0].find_parent('select')
                if parent:
                    parent_id = parent.get('id', '').lower()
                    if 'color' in parent_id:
                        variation_type = 'color'
                    elif 'size' in parent_id:
                        variation_type = 'size'
                
                for option in options:
                    value = option.get('value')
                    text = option.get_text(strip=True)
                    if value and text and value != '':
                        variations.append({
                            'type': variation_type,
                            'value': value,
                            'text': text
                        })
        
        return variations