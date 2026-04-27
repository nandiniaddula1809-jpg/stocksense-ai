"""
DrishyaMitra AI Agent - Photo Processing Pipeline

Orchestrates all AI modules to process uploaded photos:
face detection, classification, captioning, and hashing.
"""
import os
import threading
from PIL import Image
from app.config import UPLOAD_DIR, THUMBNAIL_DIR, THUMBNAIL_SIZE
from app.database import SessionLocal, Photo, Tag, Face, Person
from app.ai.face_recognition_module import (
    detect_faces, encode_face, serialize_encoding,
    deserialize_encoding, match_face
)
from app.ai.classifier import classify_image
from app.ai.captioner import generate_caption, generate_caption_from_image
from app.ai.duplicate_detector import compute_hash


def create_thumbnail(image_path: str, filename: str) -> str:
    """Create a thumbnail for the uploaded image."""
    try:
        img = Image.open(image_path)
        img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
        
        thumb_path = os.path.join(THUMBNAIL_DIR, filename)
        # Convert to RGB if necessary (handles RGBA, P mode, etc.)
        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")
        img.save(thumb_path, "JPEG", quality=85)
        return thumb_path
    except Exception as e:
        print(f"Thumbnail creation error: {e}")
        return None


def process_photo(photo_id: int):
    """
    Full processing pipeline for a single photo.
    Runs all AI modules and updates the database.
    
    This is designed to be run in a background thread.
    """
    db = SessionLocal()
    try:
        photo = db.query(Photo).filter(Photo.id == photo_id).first()
        if not photo:
            return

        image_path = photo.filepath
        if not os.path.exists(image_path):
            return

        print(f"[Pipeline] Processing: {photo.filename}")

        # --- Step 1: Get image dimensions ---
        try:
            with Image.open(image_path) as img:
                photo.width, photo.height = img.size
                photo.file_size = os.path.getsize(image_path)
        except Exception as e:
            print(f"  [Meta] Error: {e}")

        # --- Step 2: Create thumbnail ---
        thumb_path = create_thumbnail(image_path, photo.filename)
        if thumb_path:
            photo.thumbnail_path = thumb_path

        # --- Step 3: Face Detection & Recognition ---
        try:
            detected_faces = detect_faces(image_path)
            print(f"  [Faces] Detected {len(detected_faces)} face(s)")

            # Load all known face encodings
            known_persons = db.query(Person).all()
            known_encodings = []
            for person in known_persons:
                for face in person.faces:
                    if face.encoding:
                        enc = deserialize_encoding(face.encoding)
                        known_encodings.append((person.id, enc))

            for bbox in detected_faces:
                encoding = encode_face(image_path, bbox)
                
                # Try to match to existing person
                person_id = None
                if encoding is not None and known_encodings:
                    person_id, similarity = match_face(encoding, known_encodings)
                    if person_id:
                        print(f"  [Faces] Matched to person {person_id} (sim={similarity:.2f})")

                # Create new person if no match
                if person_id is None:
                    new_person = Person(name="Unknown", representative_photo_id=photo.id)
                    db.add(new_person)
                    db.flush()
                    person_id = new_person.id
                    print(f"  [Faces] Created new person {person_id}")

                # Save face record
                face_record = Face(
                    photo_id=photo.id,
                    person_id=person_id,
                    bbox_x=bbox["x"],
                    bbox_y=bbox["y"],
                    bbox_w=bbox["w"],
                    bbox_h=bbox["h"],
                    encoding=serialize_encoding(encoding) if encoding is not None else None,
                )
                db.add(face_record)

                # Add to known encodings for subsequent faces in same image
                if encoding is not None:
                    known_encodings.append((person_id, encoding))

        except Exception as e:
            print(f"  [Faces] Error: {e}")

        # --- Step 4: Image Classification ---
        tags_data = []
        try:
            tags_data = classify_image(image_path)
            print(f"  [Tags] Generated {len(tags_data)} tag(s)")

            for tag_info in tags_data:
                tag = Tag(
                    photo_id=photo.id,
                    tag_name=tag_info["tag_name"],
                    confidence=tag_info["confidence"],
                    category=tag_info.get("category", "object"),
                )
                db.add(tag)

        except Exception as e:
            print(f"  [Tags] Error: {e}")

        # --- Step 5: Caption Generation (Groq Vision → fallback to rule-based) ---
        try:
            # Try Groq Vision API for AI-powered caption
            caption = generate_caption_from_image(image_path)

            # Fallback to rule-based if Groq fails
            if not caption:
                face_dicts = [{"person_id": f.person_id} for f in db.query(Face).filter(Face.photo_id == photo.id).all()]
                person_names = {}
                for f in face_dicts:
                    pid = f["person_id"]
                    if pid:
                        person = db.query(Person).filter(Person.id == pid).first()
                        if person:
                            person_names[pid] = person.name
                caption = generate_caption(tags_data, face_dicts, person_names)

            photo.caption = caption
            print(f"  [Caption] {caption}")

        except Exception as e:
            print(f"  [Caption] Error: {e}")

        # --- Step 6: Perceptual Hash ---
        try:
            phash = compute_hash(image_path)
            photo.perceptual_hash = phash
            print(f"  [Hash] {phash[:20]}...")

        except Exception as e:
            print(f"  [Hash] Error: {e}")

        # Mark as processed
        photo.is_processed = True
        db.commit()
        print(f"[Pipeline] Completed: {photo.filename}")

    except Exception as e:
        print(f"[Pipeline] Fatal error processing photo {photo_id}: {e}")
        db.rollback()
    finally:
        db.close()


def process_photo_async(photo_id: int):
    """Run photo processing in a background thread."""
    thread = threading.Thread(target=process_photo, args=(photo_id,), daemon=True)
    thread.start()
    return thread
