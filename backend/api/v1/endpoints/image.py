import time
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.analyzers.image_analyzer import analyze_image
from backend.database import crud
from backend.database.session import get_db
from backend.models.schemas import AnalysisReport

router = APIRouter()


@router.post(
    "/analyze/image",
    response_model=AnalysisReport,
    summary="Analyze a screenshot or image",
    description="Upload an image (screenshot, poster, etc.) to extract text and URLs via OCR, then analyze for threats.",
)
async def api_analyze_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Endpoint for multimodal image analysis."""
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail=f"File must be an image. Received: {file.content_type}",
        )

    try:
        contents = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read image data: {str(e)}")

    if not contents:
        raise HTTPException(status_code=400, detail="Empty image data received.")

    start_time = time.time()
    report = await analyze_image(contents, file.filename or "screenshot.png")
    _ = round(time.time() - start_time, 3)

    crud.save_analysis(db, report, raw_content=file.filename or "screenshot.png")
    return report
