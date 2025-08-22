from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from model import predict_image  # Your ML model
from firebase_admin import credentials, firestore
import firebase_admin
import uvicorn
import uuid
from datetime import datetime
from recommendation import router as recommendations_router
# Initialize FastAPI app
app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Firebase Init
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

# Root endpoint
@app.get("/")
def read_root():
    return {"message": "Backend is working!"}

# Prediction endpoint
@app.post("/predict")
async def predict(file: UploadFile = File(...)):
    try:
        image_bytes = await file.read()
        prediction = predict_image(image_bytes)

        return {
            "category": prediction.get("general_label", "Uncategorized"),
            "label": prediction.get("label", ""),
        }
    except Exception as e:
        print("Prediction Error:", str(e))
        raise HTTPException(status_code=500, detail="Prediction failed")


app.include_router(recommendations_router)

# Save recommendation endpoint (optional for persistence)
@app.post("/save_recommendation")
def save_recommendation(userId: str, recommendations: list, items: list, score: float, styleMatch: float):
    try:
        outfitId = str(uuid.uuid4())
        generatedAt = datetime.now().isoformat()

        rec_data = {
            "userId": userId,
            "recommendations": recommendations,
            "outfitId": outfitId,
            "items": items,
            "score": score,
            "styleMatch": styleMatch,
            "generatedAt": generatedAt
        }

        db.collection("Recommendations").add(rec_data)

        return {"status": "success", "data": rec_data}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# Run server
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
