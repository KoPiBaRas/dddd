import random
import time
from typing import List, Dict

MOCK_VIDEOS = {
    "бизнес": [
        "https://vm.tiktok.com/biz1",
        "https://vm.tiktok.com/biz2"
    ],
    "игры": [
        "https://vm.tiktok.com/game1",
        "https://vm.tiktok.com/game2"
    ],
    "мемы": [
        "https://vm.tiktok.com/mem1",
        "https://vm.tiktok.com/mem2"
    ],
    "технологии": [
        "https://vm.tiktok.com/tech1",
        "https://vm.tiktok.com/tech2"
    ],
    "лайфхаки": [
        "https://vm.tiktok.com/life1",
        "https://vm.tiktok.com/life2"
    ],
}

def get_mock_videos() -> List[Dict]:
    results = []
    now = int(time.time())
    for niche, urls in MOCK_VIDEOS.items():
        for url in urls:
            base_views = random.randint(2000, 20000)
            growth = random.uniform(0.2, 0.9)
            views = int(base_views * (1 + growth))
            likes = int(views * random.uniform(0.05, 0.15))
            comments = int(views * random.uniform(0.005, 0.03))
            shares = int(views * random.uniform(0.01, 0.05))
            results.append({
                "url": url,
                "views": views,
                "likes": likes,
                "comments": comments,
                "shares": shares,
                "timestamp": now,
                "description": "Описание видео",
                "hashtags": [f"#{niche}", "#тренд"],
                "niche": niche
            })
    return results