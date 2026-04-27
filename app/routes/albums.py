"""
DrishyaMitra AI Agent - Album Routes

Smart album management: auto-generation by category, people, and date.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from collections import defaultdict
from datetime import datetime
from app.database import get_db, Photo, Tag, Face, Person, Album, album_photos

router = APIRouter(prefix="/api/albums", tags=["albums"])


@router.get("")
def list_albums(db: Session = Depends(get_db)):
    """List all albums."""
    albums = db.query(Album).order_by(Album.created_date.desc()).all()
    return {
        "total": len(albums),
        "albums": [a.to_dict() for a in albums],
    }


@router.get("/{album_id}")
def get_album(album_id: int, db: Session = Depends(get_db)):
    """Get photos in a specific album."""
    album = db.query(Album).filter(Album.id == album_id).first()
    if not album:
        return {"error": "Album not found"}
    return {
        "album": album.to_dict(),
        "photos": [p.to_dict() for p in album.photos],
    }


@router.post("/generate")
def generate_smart_albums(db: Session = Depends(get_db)):
    """
    Auto-generate smart albums from photo tags, faces, and dates.
    Creates albums for: categories, people, and time periods.
    """
    # Clear existing auto-generated albums
    db.query(Album).filter(Album.album_type != "manual").delete()
    db.commit()

    created_albums = []
    photos = db.query(Photo).filter(Photo.is_processed == True).all()

    if not photos:
        return {"message": "No processed photos found", "albums": []}

    # --- Category-based albums ---
    category_photos = defaultdict(list)
    for photo in photos:
        for tag in photo.tags:
            cat = tag.category
            if cat and cat not in ("object",):
                category_photos[cat].append(photo)

    for category, cat_photos in category_photos.items():
        unique_photos = list({p.id: p for p in cat_photos}.values())
        if len(unique_photos) >= 1:
            album_name = category.replace("_", " ").title()
            album = Album(
                name=f"📁 {album_name}",
                album_type="scene",
                cover_photo_id=unique_photos[0].id,
            )
            db.add(album)
            db.flush()
            for p in unique_photos:
                album.photos.append(p)
            created_albums.append(album_name)

    # --- Person-based albums ---
    persons = db.query(Person).all()
    for person in persons:
        face_photos = list({f.photo_id for f in person.faces})
        if face_photos:
            photos_for_person = db.query(Photo).filter(Photo.id.in_(face_photos)).all()
            album = Album(
                name=f"👤 {person.name}",
                album_type="person",
                cover_photo_id=face_photos[0],
            )
            db.add(album)
            db.flush()
            for p in photos_for_person:
                album.photos.append(p)
            created_albums.append(f"Person: {person.name}")

    # --- Date-based albums ---
    date_photos = defaultdict(list)
    for photo in photos:
        if photo.upload_date:
            month_key = photo.upload_date.strftime("%B %Y")
            date_photos[month_key].append(photo)

    for month_name, month_photos in date_photos.items():
        if len(month_photos) >= 1:
            album = Album(
                name=f"📅 {month_name}",
                album_type="date",
                cover_photo_id=month_photos[0].id,
            )
            db.add(album)
            db.flush()
            for p in month_photos:
                album.photos.append(p)
            created_albums.append(f"Date: {month_name}")

    db.commit()

    return {
        "message": f"Generated {len(created_albums)} smart album(s)",
        "albums_created": created_albums,
    }
