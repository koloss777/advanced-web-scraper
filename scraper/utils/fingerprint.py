import random
from typing import Dict, List

class FingerprintGenerator:
    """Generate realistic browser fingerprints to avoid detection"""
    
    def __init__(self):
        self.screen_resolutions = [
            {'width': 1920, 'height': 1080},
            {'width': 1366, 'height': 768},
            {'width': 1440, 'height': 900},
            {'width': 1600, 'height': 900},
            {'width': 2560, 'height': 1440},
            {'width': 1280, 'height': 720},
        ]
        
        self.webgl_vendors = [
            "Intel Inc.",
            "NVIDIA Corporation", 
            "ATI Technologies Inc.",
            "AMD",
            "Qualcomm"
        ]
        
        self.webgl_renderers = [
            "Intel Iris OpenGL Engine",
            "NVIDIA GeForce GTX 1060",
            "AMD Radeon RX 580", 
            "Intel HD Graphics 630",
            "ANGLE (Intel, Intel(R) HD Graphics 630 Direct3D11 vs_5_0 ps_5_0, D3D11)",
            "ANGLE (NVIDIA, NVIDIA GeForce GTX 1050 Ti Direct3D11 vs_5_0 ps_5_0, D3D11)"
        ]
        
        self.platforms = [
            "Win32",
            "MacIntel", 
            "Linux x86_64"
        ]
        
        self.languages = [
            ["en-US", "en"],
            ["en-GB", "en"],
            ["de-DE", "de", "en"],
            ["fr-FR", "fr", "en"],
            ["es-ES", "es", "en"]
        ]
    
    def generate_screen_fingerprint(self) -> Dict:
        """Generate random screen fingerprint"""
        resolution = random.choice(self.screen_resolutions)
        
        return {
            'screen_width': resolution['width'],
            'screen_height': resolution['height'],
            'available_width': resolution['width'],
            'available_height': resolution['height'] - random.randint(30, 80),  # Account for taskbar
            'color_depth': random.choice([24, 32]),
            'pixel_depth': random.choice([24, 32])
        }
    
    def generate_webgl_fingerprint(self) -> Dict:
        """Generate WebGL fingerprint"""
        return {
            'vendor': random.choice(self.webgl_vendors),
            'renderer': random.choice(self.webgl_renderers),
            'version': f"OpenGL ES {random.choice(['2.0', '3.0'])}",
            'shading_language_version': f"WebGL GLSL ES {random.choice(['1.0', '3.0'])}"
        }
    
    def generate_navigator_fingerprint(self) -> Dict:
        """Generate navigator properties"""
        platform = random.choice(self.platforms)
        languages = random.choice(self.languages)
        
        return {
            'platform': platform,
            'languages': languages,
            'language': languages[0],
            'hardware_concurrency': random.choice([2, 4, 6, 8, 12, 16]),
            'device_memory': random.choice([2, 4, 8, 16]),
            'max_touch_points': 0 if platform != "MacIntel" else random.choice([0, 5])
        }
    
    def generate_timezone_fingerprint(self) -> Dict:
        """Generate timezone fingerprint"""
        timezones = [
            'America/New_York',
            'America/Los_Angeles', 
            'Europe/London',
            'Europe/Berlin',
            'Asia/Tokyo',
            'Australia/Sydney'
        ]
        
        return {
            'timezone': random.choice(timezones),
            'timezone_offset': random.randint(-720, 720)
        }
    
    def generate_canvas_noise(self) -> str:
        """Generate canvas noise for fingerprint protection"""
        noise_level = random.uniform(0.1, 0.5)
        return f"""
        const canvas = document.createElement('canvas');
        const ctx = canvas.getContext('2d');
        const imageData = ctx.createImageData(100, 100);
        
        for (let i = 0; i < imageData.data.length; i += 4) {{
            imageData.data[i] = Math.floor(Math.random() * 256 * {noise_level});
            imageData.data[i + 1] = Math.floor(Math.random() * 256 * {noise_level});
            imageData.data[i + 2] = Math.floor(Math.random() * 256 * {noise_level});
            imageData.data[i + 3] = 255;
        }}
        
        ctx.putImageData(imageData, 0, 0);
        """
    
    def generate_complete_fingerprint(self) -> Dict:
        """Generate complete browser fingerprint"""
        return {
            'screen': self.generate_screen_fingerprint(),
            'webgl': self.generate_webgl_fingerprint(),
            'navigator': self.generate_navigator_fingerprint(),
            'timezone': self.generate_timezone_fingerprint(),
            'canvas_noise': self.generate_canvas_noise()
        }