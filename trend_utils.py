import requests
import cv2
import numpy as np
from io import BytesIO
from PIL import Image

PEXELS_API_KEY = "D6mUZxfNcJLoG5fBj3m9MUmfVbTs1c0JZr18pwqPj1ylm1jcTz7XwqhA"

# ✅ Fallback colors (safe default palette if API/colors fail)
FALLBACK_COLORS = [
    (255, 0, 0),    # Red
    (0, 255, 0),    # Green
    (0, 0, 255),    # Blue
    (255, 255, 0),  # Yellow
    (255, 192, 203) # Pink
]

def fetch_trending_images(query="fashion trends", per_page=10):
    url = f"https://api.pexels.com/v1/search?query={query}&per_page={per_page}"
    headers = {"Authorization": PEXELS_API_KEY}

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            print(f"[trends] Failed to fetch trending images (status {response.status_code})")
            return []
        data = response.json()
        photos = [photo["src"]["medium"] for photo in data.get("photos", [])]
        if not photos:
            print("[trends] No photos found in API response")
        return photos
    except Exception as e:
        print(f"[trends] Error fetching images: {e}")
        return []


def fast_extract_colors(image_url, k=3):
    try:
        response = requests.get(image_url, timeout=5)
        if response.status_code != 200:
            print(f"[trends] Failed to download image {image_url}")
            return []
        img = Image.open(BytesIO(response.content)).convert("RGB")
        img = np.array(img)

        # Resize for faster processing
        img = cv2.resize(img, (50, 50))
        pixels = img.reshape(-1, 3)

        # Get top k unique colors by frequency
        unique, counts = np.unique(pixels, axis=0, return_counts=True)
        top_colors = unique[np.argsort(-counts)][:k]

        return [tuple(map(int, c)) for c in top_colors]

    except Exception as e:
        print(f"[trends] Color extraction failed for {image_url}: {e}")
        return []


def fetch_trend_colors():
    images = fetch_trending_images()
    all_colors = []

    for url in images:
        colors = fast_extract_colors(url, k=2)  # 2 colors per image
        if colors:
            all_colors.extend(colors)

    if not all_colors:
        print("[trends] No colors extracted, using fallback colors")
        return FALLBACK_COLORS

    print(f"[trends] Extracted {len(all_colors)} colors")
    return all_colors
