# backend/app/utils.py
from colorthief import ColorThief
import requests
from io import BytesIO

def extract_dominant_colors(image_urls):
    from colorthief import ColorThief
    import requests
    from io import BytesIO

    dominant_colors = []
    for url in image_urls:
        try:
            response = requests.get(url)
            color_thief = ColorThief(BytesIO(response.content))
            dominant_color = color_thief.get_color(quality=1)
            dominant_colors.append(dominant_color)
        except Exception as e:
            print(f"[extract_colors] Failed for {url}: {e}")

    return dominant_colors
