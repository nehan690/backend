# backend/app/firebase_utils.py
import firebase_admin
from firebase_admin import credentials, firestore
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional

# --- Initialize Firebase once ---
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")  # keep this file in backend/app/
    firebase_admin.initialize_app(cred)

db = firestore.client()


def _to_rgb_tuple(value) -> Optional[Tuple[int, int, int]]:
    """
    Accept (r,g,b) tuple, [r,g,b] list, or "r,g,b" string and return an (r,g,b) tuple.
    """
    if value is None:
        return None
    if isinstance(value, (list, tuple)) and len(value) == 3:
        try:
            return tuple(int(x) for x in value)
        except Exception:
            return None
    if isinstance(value, str):
        try:
            parts = [int(x.strip()) for x in value.split(",")]
            if len(parts) == 3:
                return tuple(parts)
        except Exception:
            return None
    return None


def get_user_preferences(uid: str) -> Dict[str, Any]:
    """
    preferences/{userId} document expected fields:
      - favorite_categories: [ "Topwear", "Bottomwear", ... ]  (optional)
      - favorite_colors: [ "255,0,0", "0,0,0" ]                (optional)
    """
    try:
        doc = db.collection("preferences").document(uid).get()
        if doc.exists:
            prefs = doc.to_dict() or {}
            # Normalize favorite_colors into tuple list for easier math later
            fav_colors = []
            for c in (prefs.get("favorite_colors") or []):
                t = _to_rgb_tuple(c)
                if t:
                    fav_colors.append(t)
            prefs["favorite_colors"] = fav_colors
            return prefs
        print(f"[preferences] No document for user {uid}")
        return {}
    except Exception as e:
        print(f"[preferences] Error fetching for {uid}: {e}")
        return {}


def get_user_wardrobe(uid: str) -> List[Dict[str, Any]]:
    """
    Fetch wardrobe items from flat structure:
      wardrobe/{autoId}
        - user_id: str
        - image_url, label, category, 
    """
    items: List[Dict[str, Any]] = []

    try:
        flat_ref = db.collection("wardrobe").where("userId", "==", uid)
        flat_docs = list(flat_ref.stream())
        for d in flat_docs:
            data = d.to_dict() or {}
            items.append({
                "image_url": data.get("image_url"),
                "label": data.get("label"),
                "category": data.get("category"),
                "dominant_color": _to_rgb_tuple(data.get("dominant_color")),
            })

        if items:
            print(f"[wardrobe] Found {len(items)} flat items for user {uid}")
            return [i for i in items if i.get("image_url")]
        else:
            print(f"[wardrobe] No wardrobe items found for user {uid}")
            return []

    except Exception as e:
        print(f"[wardrobe] Error fetching flat structure for {uid}: {e}")
        return []

def store_user_recommendations(uid: str, looks: List[Dict[str, Any]]) -> None:
   
    try:
        doc_ref = db.collection("recommendations").document(uid)
        payload = {
            "created_at": firestore.SERVER_TIMESTAMP,
            "recommendations": looks,
        }
        doc_ref.set(payload, merge=True)
        print(f"[recommendations] Saved {len(looks)} looks for user {uid}")
    except Exception as e:
        print(f"[recommendations] Error saving for {uid}: {e}")
