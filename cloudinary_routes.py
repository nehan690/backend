from fastapi import FastAPI, UploadFile, File, HTTPException
import cloudinary
import cloudinary.uploader
import os

app = FastAPI()

# Configure Cloudinary (replace with your real credentials)
cloudinary.config( 
    cloud_name = "dlqigbfjg", 
    api_key = "471215511286914", 
    api_secret = "cxxlSh_8afHVyiJ3HIqD_A6mQYw" 
)

@app.post("/upload-image/")
async def upload_image(file: UploadFile = File(...)):
    try:
        temp_file = f"temp_{file.filename}"
        with open(temp_file, "wb") as f:
            f.write(await file.read())

        upload_result = cloudinary.uploader.upload(
            temp_file,
            folder="wardrobe",
            background_removal="cloudinary_ai"
        )

        os.remove(temp_file)

        return {
            "success": True,
            "url": upload_result.get("secure_url"),
            "public_id": upload_result.get("public_id")
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/delete-image/{public_id}")
async def delete_image(public_id: str):
    try:
        result = cloudinary.uploader.destroy(public_id)
        return {"success": True, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
