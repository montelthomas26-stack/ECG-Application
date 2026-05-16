from fastapi import APIRouter, HTTPException, UploadFile, File
from services.process_ecg_plotly import process_ecg
import tempfile, os

router = APIRouter(prefix="/ecg", tags=["ECG Processing"])

@router.post("/upload")
async def upload_ecg(file: UploadFile = File(...)):
    # Validate file type
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported.")
    
    # Save uploaded file to a temporary location
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name
    
    try:
        result = process_ecg(tmp_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        os.remove(tmp_path)  # Clean up temp file
    
    return result


