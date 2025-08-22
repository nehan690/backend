# recommendation.py
import random
import time
from functools import lru_cache
from typing import Dict, Any, List, Tuple, Optional
from fastapi import APIRouter, HTTPException
from firebase_admin import credentials, firestore
import firebase_admin

try:
    # If you have the fast trend utils, use them; otherwise we’ll fall back
    from trend_utils import fetch_trend_colors as _fetch_trend_colors
except Exception:
    _fetch_trend_colors = None

router = APIRouter()

# ---- Firebase init (safe if already initialized elsewhere) ----
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
db = firestore.client()

LOOK_NAMES = ["Casual", "Formal", "Sporty", "Streetwear", "Business Casual", "Ethnic", "Bohemian"]
STYLE_KEYWORDS = {
    "Casual": ["jeans", "tshirt", "tee", "top", "sneakers", "sandals"],
    "Formal": ["blazer", "shirt", "trousers", "heels", "suit", "tie"],
    "Sporty": ["sports", "track", "sneakers", "jersey", "gym", "shorts"],
    "Streetwear": ["hoodie", "sneakers", "cap", "baggy", "jacket"],
    "Business Casual": ["blazer", "chinos", "loafers", "shirt"],
    "Ethnic": ["saree", "kurta", "lehenga", "shalwar", "ethnic", "bindi"],
    "Bohemian": ["boho", "skirt", "beads", "flowy", "bracelet"]
}
FINE_TO_GENERAL = {
    # Footwear
    "Casual Shoes": "Footwear", "Heels": "Footwear", "Flip Flops": "Footwear",
    "Formal Shoes": "Footwear", "Sandals": "Footwear", "Booties": "Footwear",
    "Sports Shoes": "Footwear", "Flats": "Footwear", "Footballs": "Footwear", "Sneakers": "Footwear",
    # Makeup
    "Lipstick": "Makeup", "Lip Gloss": "Makeup", "Lip Liner": "Makeup", "Lip Care": "Makeup",
    "Foundation and Primer": "Makeup", "Compact": "Makeup", "Highlighter and Blush": "Makeup",
    "Concealer": "Makeup", "Eyeshadow": "Makeup", "Kajal and Eyeliner": "Makeup",
    "Mascara": "Makeup", "Perfume and Body Mist": "Makeup", "Nail Polish": "Makeup",
    # Jewelry
    "Necklace and Chains": "Jewelry", "Pendant": "Jewelry", "Bracelet": "Jewelry",
    "Ring": "Jewelry", "Bangle": "Jewelry", "Earrings": "Jewelry", "Jewellery Set": "Jewelry",
    # Bags
    "Clutches": "Bags", "Handbags": "Bags", "Wallets": "Bags", "Duffel Bag": "Bags",
    "Laptop Bag": "Bags", "Rucksacks": "Bags", "Messenger Bag": "Bags", "Waist Pouch": "Bags",
    # Outfits
    "Sarees": "Outfits", "Dresses": "Outfits", "Kurtis": "Outfits", "Kurta Sets": "Outfits",
    "Jeans": "Outfits", "Tops": "Outfits", "Jackets": "Outfits", "Skirts": "Outfits",
    "Blazers": "Outfits", "Shirts": "Outfits", "Tunics": "Outfits", "Sweaters": "Outfits",
    # Accessories
    "Watches": "Accessories", "Sunglasses": "Accessories", "Caps": "Accessories",
    "Gloves": "Accessories", "Glasses": "Accessories", "Anklets": "Accessories",
    # Beauty
    "Body Lotion": "Beauty", "Face Wash and Cleanser": "Beauty", "Eye Cream": "Beauty",
    "Face Moisturisers": "Beauty", "Mask and Peel": "Beauty", "Deodorant": "Beauty",
    "Fragrance Gift Set": "Beauty",
    # Gift Sets
    "Accessory Gift Set": "Accessories",
}
GENERAL_BUCKETS = {"Outfits", "Footwear", "Bags", "Jewelry", "Accessories", "Makeup", "Beauty"}


def pick_item(category, wardrobe, used_ids, optional=False):
    candidates = [w for w in wardrobe if w["category"] == category and w["id"] not in used_ids]
    if not candidates:
        return None if optional else None
    choice = random.choice(candidates)
    used_ids.add(choice["id"])
    return choice


@lru_cache(maxsize=1)
def fallback_trend_colors() -> List[Tuple[int, int, int]]:
    return [
        (0, 0, 0), (255, 255, 255), (245, 245, 220), (128, 128, 128),
        (165, 42, 42), (210, 180, 140), (70, 130, 180), (0, 128, 128)
    ]


def get_trend_colors_fast() -> List[Tuple[int, int, int]]:
    try:
        if _fetch_trend_colors:
            cols = _fetch_trend_colors()
            if cols:
                fixed = []
                for c in cols:
                    try:
                        fixed.append(tuple(int(x) for x in c[:3]))
                    except Exception:
                        continue
                if fixed:
                    return fixed
    except Exception:
        pass
    return fallback_trend_colors()


def color_distance(c1: Tuple[int, int, int], c2: Tuple[int, int, int]) -> float:
    return ((c1[0]-c2[0])**2 + (c1[1]-c2[1])**2 + (c1[2]-c2[2])**2) ** 0.5


def normalize_general(raw_category: str, label: str) -> str:
    if raw_category and raw_category in GENERAL_BUCKETS:
        return raw_category
    if label and label in FINE_TO_GENERAL:
        return FINE_TO_GENERAL[label]
    if raw_category and raw_category in FINE_TO_GENERAL:
        return FINE_TO_GENERAL[raw_category]
    return "Accessories"


def dominant_color_from_doc(doc: Dict[str, Any]) -> Optional[Tuple[int, int, int]]:
    col = doc.get("dominantColor")
    if isinstance(col, (list, tuple)) and len(col) >= 3:
        try:
            return (int(col[0]), int(col[1]), int(col[2]))
        except Exception:
            return None
    col2 = doc.get("color")
    if isinstance(col2, (list, tuple)) and len(col2) >= 3:
        try:
            return (int(col2[0]), int(col2[1]), int(col2[2]))
        except Exception:
            return None
    return None


def score_item(item: Dict[str, Any], fav_buckets: List[str], trend_cols: List[Tuple[int, int, int]]) -> float:
    score = 0.0
    if fav_buckets:
        if item["general"] in fav_buckets:
            score += 15
        else:
            score += 3
    else:
        score += 5
    col = dominant_color_from_doc(item)
    if col and trend_cols:
        try:
            dmin = min(color_distance(col, t) for t in trend_cols)
            score += max(0.0, 100.0 - dmin)
        except Exception:
            score += 25
    else:
        score += 25
    score += random.uniform(0, 2.0)
    return float(score)


def classify_style_from_items(items) -> str:
    counts = {style: 0 for style in STYLE_KEYWORDS}
    for it in items:
        if not it:
            continue
        label = (it.get("label") or "").lower()
        for style, keywords in STYLE_KEYWORDS.items():
            if any(k in label for k in keywords):
                counts[style] += 1
    best = max(counts, key=counts.get)
    return best if counts[best] > 0 else "Casual"


def to_look_dict(selected_items: Dict[str, Optional[Dict[str, Any]]],
                 total_score: float, look_name: str) -> Dict[str, Any]:
    items = []

    def push_item(cat_name: str, it: Optional[Dict[str, Any]]):
        if not it:
            return
        items.append({
            "category": cat_name,
            "label": it.get("label", ""),
            "imageUrl": it.get("imageUrl"),
            "image_url": it.get("imageUrl"),
        })

    for cat in GENERAL_BUCKETS:
        push_item(cat, selected_items.get(cat))

    style_name = classify_style_from_items(items)
    return {
        "lookName": style_name,
        "items": items,
        "score": float(total_score),
        "styleMatch": round(random.uniform(0.80, 0.97), 2)
    }


def generate_three_looks(selected_items: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    scores = {style: 0 for style in LOOK_NAMES}
    for item in selected_items:
        text = (str(item.get("label", "")) + " " + str(item.get("category", ""))).lower()
        for style, keywords in STYLE_KEYWORDS.items():
            for kw in keywords:
                if kw in text:
                    scores[style] += 1
    ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    chosen = [s for s, sc in ranked if sc > 0][:3]
    while len(chosen) < 3:
        extra = random.choice(LOOK_NAMES)
        if extra not in chosen:
            chosen.append(extra)
    return [{"name": style} for style in chosen]


# ---- Main endpoint ----
@router.get("/recommendations/{uid}")
def get_recommendations(uid: str):
    t0 = time.time()
    try:
        cursor = db.collection("wardrobe").where("userId", "==", uid).stream()
        raw_items = []
        for doc in cursor:
            d = doc.to_dict() or {}
            if not d.get("imageUrl"):
                continue
            raw_items.append(d)

        if not raw_items:
            dummy = {
                "recommendations": [{
                    "style": "Complete Look",
                    "items": [
                        {"category": "Outfits", "label": "Default Outfit",
                         "imageUrl": "https://dummyimage.com/320x400/111/fff&text=Outfit",
                         "image_url": "https://dummyimage.com/320x400/111/fff&text=Outfit"},
                        {"category": "Footwear", "label": "Default Shoes",
                         "imageUrl": "https://dummyimage.com/320x400/222/fff&text=Shoes",
                         "image_url": "https://dummyimage.com/320x400/222/fff&text=Shoes"},
                        {"category": "Bags", "label": "Default Bag",
                         "imageUrl": "https://dummyimage.com/320x400/333/fff&text=Bag",
                         "image_url": "https://dummyimage.com/320x400/333/fff&text=Bag"},
                        {"category": "Jewelry", "label": "Default Jewelry",
                         "imageUrl": "https://dummyimage.com/320x400/444/fff&text=Jewelry",
                         "image_url": "https://dummyimage.com/320x400/444/fff&text=Jewelry"},
                    ],
                    "score": 60.0,
                    "styleMatch": 0.88
                }],
                "lookName": [],
                "time_taken": round(time.time() - t0, 3),
                "used_favorites": []
            }
            db.collection("recommendations").document(uid).set({
                "recommendations": dummy["recommendations"],
                "generated_at": firestore.SERVER_TIMESTAMP
            })
            return dummy

        try:
            pref_snap = db.collection("preferences").document(uid).get()
            prefs = pref_snap.to_dict() if pref_snap.exists else {}
        except Exception:
            prefs = {}
        favs = prefs.get("favorite_categories") or []
        favorite_buckets = []
        for f in favs:
            if f in GENERAL_BUCKETS:
                favorite_buckets.append(f)
            elif f in FINE_TO_GENERAL:
                favorite_buckets.append(FINE_TO_GENERAL[f])
        favorite_buckets = list({*favorite_buckets})

        trend_cols = get_trend_colors_fast()
        items: List[Dict[str, Any]] = []
        for w in raw_items:
            general = normalize_general(w.get("category", ""), w.get("label", ""))
            item = {**w, "general": general}
            item["score"] = score_item(item, favorite_buckets, trend_cols)
            items.append(item)

        buckets: Dict[str, List[Dict[str, Any]]] = {}
        for it in items:
            buckets.setdefault(it["general"], []).append(it)
        for k in buckets:
            buckets[k].sort(key=lambda x: x.get("score", 0), reverse=True)

        looks: List[Dict[str, Any]] = []

        def pick_best(cat: str) -> Optional[Dict[str, Any]]:
            arr = buckets.get(cat) or []
            return arr[0] if arr else None

        outfits = (buckets.get("Outfits") or [])[:5]
        shoes = (buckets.get("Footwear") or [])[:5]
        bags = (buckets.get("Bags") or [])[:5]
        jewels = (buckets.get("Jewelry") or [])[:5]
        makeup = (buckets.get("Makeup") or [])[:5]
        accessories = (buckets.get("Accessories") or [])[:5]
        beauty = (buckets.get("Beauty") or [])[:5]

        used_ids: set = set()
        if outfits and shoes:
            for o in outfits:
                for s in shoes:
                    def _iid(x):
                        return (x.get("id") or x.get("imageUrl") or x.get("image_url"))

                    if _iid(o) in used_ids or _iid(s) in used_ids:
                        continue
                    used_ids.update(i for i in (_iid(o), _iid(s)) if i)

                    def _pick_unused(seq):
                        if not seq:
                            return None
                        for it in seq:
                            k = _iid(it)
                            if k and k not in used_ids:
                                used_ids.add(k)
                                return it
                        return None

                    for _ in range(3):
                        selected_items = {
                            "Outfits": _pick_unused(outfits),
                            "Footwear": _pick_unused(shoes),
                            "Bags": _pick_unused(bags),
                            "Jewelry": _pick_unused(jewels),
                            "Accessories": _pick_unused(accessories),
                            "Makeup": _pick_unused(makeup),
                            "Beauty": _pick_unused(beauty)
                        }
                        name = classify_style_from_items(list(selected_items.values()))
                        total_score = sum(it.get("score", 0) for it in selected_items.values() if it)
                        looks.append(to_look_dict(selected_items, total_score, name))

        else:
            o = pick_best("Outfits")
            f = pick_best("Footwear")
            bag = pick_best("Bags")
            j = pick_best("Jewelry")
            a = pick_best("Accessories")
            m = pick_best("Makeup")
            beauty_best = pick_best("Beauty")

            pool = [it for it in items if it.get("imageUrl")]
            random.shuffle(pool)

            if not o and pool:
                o = pool.pop(0)
            if not f and pool:
                f = pool.pop(0)
            if not o and not f and len(pool) >= 2:
                o, f = pool[0], pool[1]
            if not bag and pool:
                bag = pool.pop(0) if random.random() < 0.7 else None
            if not j and pool:
                j = pool.pop(0) if random.random() < 0.7 else None

            if o or f:
                total = (o["score"] if o else 40) + (f["score"] if f else 40) + \
                        (bag["score"] if bag else 0) + (j["score"] if j else 0)
                selected_items = {
                    "Outfits": o,
                    "Footwear": f,
                    "Bags": bag,
                    "Jewelry": j,
                    "Accessories": a,
                    "Makeup": m,
                    "Beauty": beauty_best
                }
                looks.append(to_look_dict(selected_items, total, "Fallback Look"))

        if not looks:
            pool = [it for it in items if it.get("imageUrl")]
            random.shuffle(pool)
            sel = pool[:4] if len(pool) >= 4 else pool[:max(1, len(pool))]
            o = next((x for x in sel if x["general"] == "Outfits"), sel[0] if sel else None)
            f = next((x for x in sel if x["general"] == "Footwear"), None)
            bag = next((x for x in sel if x["general"] == "Bags"), None)
            j = next((x for x in sel if x["general"] == "Jewelry"), None)
            a = next((x for x in sel if x["general"] == "Accessories"), None)
            m = next((x for x in sel if x["general"] == "Makeup"), None)
            beauty_best = next((x for x in sel if x["general"] == "Beauty"), None)

            selected_items = {
                "Outfits": o,
                "Footwear": f,
                "Bags": bag,
                "Jewelry": j,
                "Accessories": a,
                "Makeup": m,
                "Beauty": beauty_best
            }
            total_score = sum(it.get("score", 0) for it in selected_items.values() if it)
            looks.append(to_look_dict(selected_items, total_score, "Minimal Look"))

        # --- Pick 3 look names ---
        look_names = generate_three_looks(
            [it for lk in looks for it in lk.get("items", [])]
        )

        # --- Prepare response ---
        response = {
            "recommendations": looks,
            "lookName": look_names,
            "time_taken": round(time.time() - t0, 3),
            "used_favorites": favorite_buckets
        }

        # --- Save to Firestore (cache) ---
        try:
            db.collection("recommendations").document(uid).set({
                "recommendations": response["recommendations"],
                "generated_at": firestore.SERVER_TIMESTAMP
            })
        except Exception as e:
            print("Failed to save recommendations:", e)

        return response

    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error generating recommendations: {e}")
