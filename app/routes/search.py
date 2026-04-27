"""
DrishyaMitra AI Agent - Search Routes

NLP-powered search, tag search, person search, and date search.
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.database import get_db, Photo, Tag, Face, Person
from app.ai.nlp_search import parse_query
from app.ai.duplicate_detector import find_duplicates

router = APIRouter(prefix="/api/search", tags=["search"])


@router.get("")
def search_photos(q: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    """
    Search photos using natural language.
    Examples: "Show photos of Rahul at the beach", "Find birthday photos from 2023"
    """
    filters = parse_query(q)
    
    query = db.query(Photo).filter(Photo.is_processed == True)
    photo_ids = set()
    has_filters = False

    # Filter by person names
    if filters["persons"]:
        has_filters = True
        for name in filters["persons"]:
            persons = db.query(Person).filter(
                Person.name.ilike(f"%{name}%")
            ).all()
            for person in persons:
                for face in person.faces:
                    photo_ids.add(face.photo_id)

    # Filter by tags/scene
    if filters["tags"]:
        has_filters = True
        tag_photo_ids = set()
        for tag_name in filters["tags"]:
            tags = db.query(Tag).filter(
                Tag.tag_name.ilike(f"%{tag_name}%")
            ).all()
            for tag in tags:
                tag_photo_ids.add(tag.photo_id)
        
        if photo_ids and filters["persons"]:
            # Intersect with person results
            photo_ids = photo_ids.intersection(tag_photo_ids) if tag_photo_ids else photo_ids
        else:
            photo_ids = tag_photo_ids

    # Filter by date range
    if filters["date_from"] and filters["date_to"]:
        has_filters = True
        date_query = db.query(Photo).filter(
            and_(
                Photo.upload_date >= filters["date_from"],
                Photo.upload_date <= filters["date_to"],
                Photo.is_processed == True,
            )
        ).all()
        date_ids = {p.id for p in date_query}
        
        if photo_ids:
            photo_ids = photo_ids.intersection(date_ids)
        else:
            photo_ids = date_ids

    # If no specific filters matched, do a broad tag search on the raw query
    if not has_filters:
        words = q.lower().split()
        for word in words:
            if len(word) > 2:
                tags = db.query(Tag).filter(Tag.tag_name.ilike(f"%{word}%")).all()
                for tag in tags:
                    photo_ids.add(tag.photo_id)
        
        # Also search captions
        caption_photos = db.query(Photo).filter(
            Photo.caption.ilike(f"%{q}%"),
            Photo.is_processed == True,
        ).all()
        for p in caption_photos:
            photo_ids.add(p.id)

    # Fetch and return results
    if photo_ids:
        photos = db.query(Photo).filter(Photo.id.in_(photo_ids)).order_by(Photo.upload_date.desc()).all()
    else:
        photos = []

    return {
        "query": q,
        "filters": {
            "persons": filters["persons"],
            "tags": filters["tags"],
            "scene": filters["scene"],
            "date_range": [
                filters["date_from"].isoformat() if filters["date_from"] else None,
                filters["date_to"].isoformat() if filters["date_to"] else None,
            ],
        },
        "total": len(photos),
        "photos": [p.to_dict() for p in photos],
    }


@router.get("/tags")
def search_by_tag(tag: str = Query(...), db: Session = Depends(get_db)):
    """Search photos by a specific tag name."""
    tags = db.query(Tag).filter(Tag.tag_name.ilike(f"%{tag}%")).all()
    photo_ids = list(set(t.photo_id for t in tags))
    photos = db.query(Photo).filter(Photo.id.in_(photo_ids)).order_by(Photo.upload_date.desc()).all()
    return {
        "tag": tag,
        "total": len(photos),
        "photos": [p.to_dict() for p in photos],
    }


@router.get("/person")
def search_by_person(name: str = Query(...), db: Session = Depends(get_db)):
    """Search photos by a person's name."""
    persons = db.query(Person).filter(Person.name.ilike(f"%{name}%")).all()
    photo_ids = set()
    for person in persons:
        for face in person.faces:
            photo_ids.add(face.photo_id)

    photos = db.query(Photo).filter(Photo.id.in_(photo_ids)).order_by(Photo.upload_date.desc()).all()
    return {
        "person": name,
        "total": len(photos),
        "photos": [p.to_dict() for p in photos],
    }


@router.get("/people")
def list_people(db: Session = Depends(get_db)):
    """List all detected people."""
    persons = db.query(Person).all()
    return {
        "total": len(persons),
        "people": [p.to_dict() for p in persons],
    }


@router.put("/people/{person_id}")
def rename_person(person_id: int, name: str = Query(...), db: Session = Depends(get_db)):
    """Rename a detected person."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        return {"error": "Person not found"}
    person.name = name
    db.commit()
    return {"message": f"Person renamed to {name}", "person": person.to_dict()}


@router.get("/duplicates")
def get_duplicates(db: Session = Depends(get_db)):
    """Find duplicate or near-duplicate photos."""
    photos = db.query(Photo).filter(
        Photo.is_processed == True,
        Photo.perceptual_hash.isnot(None),
    ).all()

    photo_dicts = [
        {"id": p.id, "filename": p.filename, "perceptual_hash": p.perceptual_hash,
         "filepath": f"/uploads/{p.filename}", "thumbnail": f"/uploads/thumbnails/{p.filename}"}
        for p in photos
    ]

    duplicate_groups = find_duplicates(photo_dicts)
    return {
        "total_groups": len(duplicate_groups),
        "groups": duplicate_groups,
    }
