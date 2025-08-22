import os
import json
import numpy as np
import tensorflow as tf
from preprocessing import preprocess_image  # Make sure this file exists

# Load your trained model
model = tf.keras.models.load_model(os.path.join(os.path.dirname(__file__), 'final_model1.h5'))

# Load labels from index_to_labels.json
labels_path = os.path.join(os.path.dirname(__file__), 'index_to_label.json')
with open(labels_path, 'r') as f:
    index_to_labels = json.load(f)

# Convert keys from strings to ints and sort by index
fine_labels = [label for index, label in sorted(index_to_labels.items(), key=lambda x: int(x[0]))]

# Mapping fine labels to general categories
fine_to_general_mapping = {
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
    "Accessory Gift Set": "Accessories"
}

# Prediction function
def predict_image(image_bytes):
    # Preprocess image
    img_array = preprocess_image(image_bytes)  # should return shape (1, h, w, 3)

    # Make prediction
    predictions = model.predict(img_array)
    predicted_index = int(np.argmax(predictions[0]))

    # Safe check
    if predicted_index >= len(fine_labels):
        return {
            "label": "Unknown",
            "general_label": "Unknown",
            "confidence": float(np.max(predictions[0]))
        }

    fine_label = fine_labels[predicted_index]
    general_label = fine_to_general_mapping.get(fine_label, "Uncategorized")

    return {
        "label": fine_label,
        "general_label": general_label,
        "confidence": float(np.max(predictions[0]))
    }
def load_model():
    return model
