import firebase_admin
from firebase_admin import credentials, firestore
import requests
from colorthief import ColorThief
from io import BytesIO

# Init Firebase
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

def extract_dominant_color(image_url):
    try:
        response = requests.get(image_url)
        response.raise_for_status()
        color_thief = ColorThief(BytesIO(response.content))
        return color_thief.get_color(quality=1)  # (R, G, B)
    except Exception as e:
        print(f"❌ Error for {image_url}: {e}")
        return None

def main():
    users = db.collection("wardrobe").stream()
    for user_doc in users:
        user_id = user_doc.id
        items = db.collection("wardrobe").document(user_id).collection("items").stream()

        for item in items:
            data = item.to_dict()
            if "dominantColor" not in data:
                image_url = data.get("imageUrl")
                if image_url:
                    color = extract_dominant_color(image_url)
                    if color:
                        db.collection("wardrobe").document(user_id).collection("items").document(item.id).update({
                            "dominantColor": color
                        })
                        print(f"✅ Updated {image_url} → {color}")

if __name__ == "__main__":
    main()
    print("🎯 All missing colors processed.")
