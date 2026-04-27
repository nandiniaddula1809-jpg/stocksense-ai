"""
DrishyaMitra AI Agent - Photo Routes

Handles photo upload, listing, details, and deletion.
"""
import os
import uuid
import shutil
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db, Photo
from app.config import UPLOAD_DIR, ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE
from app.processing import process_photo_async

router = APIRouter(prefix="/api/photos", tags=["photos"])


@router.post("/upload")
async def upload_photos(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    """Upload one or more photos and trigger AI processing."""
    uploaded = []
    errors = []

    for file in files:
        # Validate extension
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            errors.append({"filename": file.filename, "error": f"Invalid file type: {ext}"})
            continue

        # Generate unique filename to avoid conflicts
        unique_name = f"{uuid.uuid4().hex[:8]}_{file.filename}"
        filepath = os.path.join(UPLOAD_DIR, unique_name)

        try:
            # Save the file
            with open(filepath, "wb") as buffer:
                content = await file.read()
                if len(content) > MAX_UPLOAD_SIZE:
                    errors.append({"filename": file.filename, "error": "File too large (max 10MB)"})
                    continue
                buffer.write(content)

            # Create database record
            photo = Photo(
                filename=unique_name,
                filepath=filepath,
                file_size=len(content),
            )
            db.add(photo)
            db.commit()
            db.refresh(photo)

            # Trigger async processing
            process_photo_async(photo.id)

            uploaded.append({
                "id": photo.id,
                "filename": unique_name,
                "original_name": file.filename,
                "status": "processing",
            })

        except Exception as e:
            errors.append({"filename": file.filename, "error": str(e)})

    return {
        "uploaded": uploaded,
        "errors": errors,
        "message": f"Uploaded {len(uploaded)} photo(s), {len(errors)} error(s)",
    }


@router.get("")
def list_photos(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """List all photos with pagination."""
    total = db.query(Photo).count()
    photos = db.query(Photo).order_by(Photo.upload_date.desc()).offset(skip).limit(limit).all()
    return {
        "total": total,
        "photos": [p.to_dict() for p in photos],
    }


@router.get("/{photo_id}")
def get_photo(photo_id: int, db: Session = Depends(get_db)):
    """Get detailed info for a single photo."""
    photo = db.query(Photo).filter(Photo.id == photo_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    return photo.to_dict()


@router.delete("/{photo_id}")
def delete_photo(photo_id: int, db: Session = Depends(get_db)):
    """Delete a photo and its file."""
    photo = db.query(Photo).filter(Photo.id == photo_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")

    # Delete files
    try:
        if os.path.exists(photo.filepath):
            os.remove(photo.filepath)
        if photo.thumbnail_path and os.path.exists(photo.thumbnail_path):
            os.remove(photo.thumbnail_path)
    except Exception:
        pass

    db.delete(photo)
    db.commit()
    return {"message": "Photo deleted", "id": photo_id}


@router.get("/status/{photo_id}")
def get_processing_status(photo_id: int, db: Session = Depends(get_db)):
    """Check if a photo has been processed."""
    photo = db.query(Photo).filter(Photo.id == photo_id).first()
    if not photo:
        raise HTTPException(status_code=404, detail="Photo not found")
    return {
        "id": photo.id,
        "is_processed": photo.is_processed,
        "filename": photo.filename,
    }
