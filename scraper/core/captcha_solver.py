import base64
import asyncio
from typing import Optional, Dict
from twocaptcha import TwoCaptcha
import httpx
import logging

logger = logging.getLogger(__name__)

class CaptchaSolver:
    """Solve various CAPTCHA types"""
    
    def __init__(self, api_key: str):
        self.solver = TwoCaptcha(api_key)
        self.httpx_client = httpx.AsyncClient()
    
    async def solve_recaptcha_v2(self, site_key: str, page_url: str) -> Optional[str]:
        """Solve ReCaptcha v2"""
        try:
            result = await asyncio.to_thread(
                self.solver.recaptcha,
                sitekey=site_key,
                url=page_url
            )
            return result['code']
        except Exception as e:
            logger.error(f"ReCaptcha v2 solve failed: {e}")
            return None
    
    async def solve_recaptcha_v3(self, site_key: str, page_url: str, action: str = 'verify') -> Optional[str]:
        """Solve ReCaptcha v3"""
        try:
            result = await asyncio.to_thread(
                self.solver.recaptcha,
                sitekey=site_key,
                url=page_url,
                version='v3',
                action=action,
                score=0.9
            )
            return result['code']
        except Exception as e:
            logger.error(f"ReCaptcha v3 solve failed: {e}")
            return None
    
    async def solve_hcaptcha(self, site_key: str, page_url: str) -> Optional[str]:
        """Solve hCaptcha"""
        try:
            result = await asyncio.to_thread(
                self.solver.hcaptcha,
                sitekey=site_key,
                url=page_url
            )
            return result['code']
        except Exception as e:
            logger.error(f"hCaptcha solve failed: {e}")
            return None
    
    async def solve_image_captcha(self, image_path: str) -> Optional[str]:
        """Solve image-based CAPTCHA"""
        try:
            result = await asyncio.to_thread(
                self.solver.normal,
                image_path
            )
            return result['code']
        except Exception as e:
            logger.error(f"Image CAPTCHA solve failed: {e}")
            return None
    
    async def inject_captcha_solution(self, page, solution: str, callback_function: str = None):
        """Inject CAPTCHA solution into page"""
        # For ReCaptcha v2
        await page.evaluate(f"""
            document.getElementById('g-recaptcha-response').innerHTML = '{solution}';
            document.getElementById('g-recaptcha-response').style.display = 'none';
        """)
        
        # Trigger callback if exists
        if callback_function:
            await page.evaluate(f"{callback_function}('{solution}')")
        else:
            # Try common callbacks
            callbacks = [
                'onSuccess', 'callback', 'grecaptcha.callback',
                '___grecaptcha_cfg.clients[0].callback'
            ]
            for cb in callbacks:
                try:
                    await page.evaluate(f"{cb}('{solution}')")
                    break
                except:
                    continue