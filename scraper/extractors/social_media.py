from typing import Dict, List, Any, Optional
from bs4 import BeautifulSoup
import json
import re
from .base import BaseExtractor

class SocialMediaExtractor(BaseExtractor):
    """Extract data from social media platforms"""
    
    async def extract_social_post(self, html: str, url: str, platform: str = "auto") -> Dict[str, Any]:
        """Extract social media post data"""
        soup = BeautifulSoup(html, 'lxml')
        
        if platform == "auto":
            platform = self.detect_platform(url)
        
        extractors = {
            'twitter': self.extract_twitter_post,
            'instagram': self.extract_instagram_post,
            'facebook': self.extract_facebook_post,
            'linkedin': self.extract_linkedin_post,
            'tiktok': self.extract_tiktok_post
        }
        
        extractor = extractors.get(platform, self.extract_generic_post)
        return await extractor(soup, url)
    
    def detect_platform(self, url: str) -> str:
        """Detect social media platform from URL"""
        if 'twitter.com' in url or 'x.com' in url:
            return 'twitter'
        elif 'instagram.com' in url:
            return 'instagram'
        elif 'facebook.com' in url:
            return 'facebook'
        elif 'linkedin.com' in url:
            return 'linkedin'
        elif 'tiktok.com' in url:
            return 'tiktok'
        else:
            return 'generic'
    
    async def extract_twitter_post(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extract Twitter/X post data"""
        post = {
            'platform': 'twitter',
            'url': url,
            'text': self.extract_twitter_text(soup),
            'author': self.extract_twitter_author(soup),
            'timestamp': self.extract_twitter_timestamp(soup),
            'media': self.extract_twitter_media(soup),
            'engagement': self.extract_twitter_engagement(soup),
            'hashtags': self.extract_hashtags(soup),
            'mentions': self.extract_mentions(soup)
        }
        
        return {k: v for k, v in post.items() if v is not None}
    
    def extract_twitter_text(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract tweet text"""
        selectors = [
            '[data-testid="tweetText"]',
            '.tweet-text',
            '.js-tweet-text',
            'span[lang]'
        ]
        
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text(strip=True)
        
        return None
    
    def extract_twitter_author(self, soup: BeautifulSoup) -> Optional[Dict[str, str]]:
        """Extract tweet author info"""
        author = {}
        
        # Username
        username_selectors = [
            '[data-testid="User-Name"] span',
            '.username',
            '.u-linkComplex-target'
        ]
        
        for selector in username_selectors:
            element = soup.select_one(selector)
            if element:
                author['username'] = element.get_text(strip=True)
                break
        
        # Display name
        name_selectors = [
            '[data-testid="User-Name"] a span',
            '.fullname',
            '.ProfileNameTruncated-link'
        ]
        
        for selector in name_selectors:
            element = soup.select_one(selector)
            if element:
                author['name'] = element.get_text(strip=True)
                break
        
        return author if author else None
    
    def extract_twitter_media(self, soup: BeautifulSoup) -> List[Dict[str, str]]:
        """Extract media from tweet"""
        media = []
        
        # Images
        for img in soup.select('img[src*="pbs.twimg.com"]'):
            src = img.get('src')
            if src:
                media.append({
                    'type': 'image',
                    'url': src
                })
        
        # Videos
        for video in soup.select('video'):
            src = video.get('src')
            if src:
                media.append({
                    'type': 'video',
                    'url': src
                })
        
        return media
    
    def extract_twitter_engagement(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Extract engagement metrics"""
        engagement = {}
        
        metrics = {
            'likes': ['[data-testid="like"]', '.ProfileTweet-action--favorite'],
            'retweets': ['[data-testid="retweet"]', '.ProfileTweet-action--retweet'],
            'replies': ['[data-testid="reply"]', '.ProfileTweet-action--reply']
        }
        
        for metric, selectors in metrics.items():
            for selector in selectors:
                element = soup.select_one(selector)
                if element:
                    text = element.get_text(strip=True)
                    count = self.extract_number_from_text(text)
                    if count is not None:
                        engagement[metric] = count
                        break
        
        return engagement
    
    async def extract_instagram_post(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extract Instagram post data"""
        # Try to find JSON data first
        json_data = self.extract_instagram_json(soup)
        if json_data:
            return self.parse_instagram_json(json_data, url)
        
        # Fallback to HTML parsing
        post = {
            'platform': 'instagram',
            'url': url,
            'caption': self.extract_instagram_caption(soup),
            'author': self.extract_instagram_author(soup),
            'media': self.extract_instagram_media(soup),
            'engagement': self.extract_instagram_engagement(soup),
            'hashtags': self.extract_hashtags(soup)
        }
        
        return {k: v for k, v in post.items() if v is not None}
    
    def extract_instagram_json(self, soup: BeautifulSoup) -> Optional[Dict]:
        """Extract Instagram JSON data from script tags"""
        scripts = soup.find_all('script', type='text/javascript')
        
        for script in scripts:
            content = script.string
            if content and 'window._sharedData' in content:
                try:
                    # Extract JSON from _sharedData
                    start = content.find('{')
                    end = content.rfind('}') + 1
                    json_str = content[start:end]
                    return json.loads(json_str)
                except json.JSONDecodeError:
                    continue
        
        return None
    
    def extract_hashtags(self, soup: BeautifulSoup) -> List[str]:
        """Extract hashtags from text"""
        text = soup.get_text()
        hashtags = re.findall(r'#(\w+)', text)
        return list(set(hashtags))
    
    def extract_mentions(self, soup: BeautifulSoup) -> List[str]:
        """Extract mentions from text"""
        text = soup.get_text()
        mentions = re.findall(r'@(\w+)', text)
        return list(set(mentions))
    
    def extract_number_from_text(self, text: str) -> Optional[int]:
        """Extract number from text (handles K, M suffixes)"""
        match = re.search(r'(\d+(?:\.\d+)?)\s*([KkMm]?)', text)
        if match:
            number = float(match.group(1))
            suffix = match.group(2).upper()
            
            if suffix == 'K':
                number *= 1000
            elif suffix == 'M':
                number *= 1000000
            
            return int(number)
        
        return None
    
    async def extract_generic_post(self, soup: BeautifulSoup, url: str) -> Dict[str, Any]:
        """Extract generic social media post data"""
        return {
            'platform': 'generic',
            'url': url,
            'title': self.extract_title(soup),
            'description': self.extract_description(soup),
            'images': self.extract_images(soup, url),
            'text': soup.get_text()[:1000],
            'hashtags': self.extract_hashtags(soup),
            'mentions': self.extract_mentions(soup)
        }