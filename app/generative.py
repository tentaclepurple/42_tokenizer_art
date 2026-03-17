import requests
from urllib.parse import quote


def generate_image(prompt):
    try:
        prompt_with_42 = f"{prompt} with the number 42"
        url = f"https://image.pollinations.ai/prompt/{quote(prompt_with_42)}"
        print(f"Generating image from: {url}")
        r = requests.get(url, timeout=60)
        print(f"Status: {r.status_code}, Size: {len(r.content)}")
        if r.status_code == 200 and len(r.content) > 0:
            path = "assets/generated.webp"
            with open(path, "wb") as f:
                f.write(r.content)
            return path
        print(f"Error: {r.status_code}")
        return None
    except Exception as e:
        print(f"Error generating image: {e}")
        return None