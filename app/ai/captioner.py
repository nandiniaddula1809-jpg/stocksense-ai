"""
DrishyaMitra AI Agent - Image Caption Generation Module

Uses Groq Vision API for AI-powered image captioning.
Falls back to rule-based captioning from tags/faces if API is unavailable.
"""
import base64
import io
from PIL import Image
from app.config import GROQ_API_KEY, GROQ_VISION_MODEL


def _get_groq_client():
    """Get Groq client (shares instance with classifier)."""
    from app.ai.classifier import _get_groq_client as get_client
    return get_client()


def _encode_image_base64(image_path: str, max_size: int = 512) -> str:
    """Read an image, resize it, and return base64 string."""
    img = Image.open(image_path)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=80)
    return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")


def generate_caption_from_image(image_path: str) -> str:
    """
    Generate a caption directly from the image using Groq Vision API.
    
    Args:
        image_path: Path to the image file
    
    Returns:
        A descriptive caption string
    """
    try:
        client = _get_groq_client()
        image_b64 = _encode_image_base64(image_path)

        response = client.chat.completions.create(
            model=GROQ_VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": (
                                "Describe this image in one concise sentence (15-25 words). "
                                "Be specific about people, objects, setting, and mood. "
                                "Return ONLY the caption, no quotes or extra text."
                            ),
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}",
                            },
                        },
                    ],
                }
            ],
            temperature=0.5,
            max_completion_tokens=100,
        )

        caption = response.choices[0].message.content.strip()
        # Clean up any quotes
        caption = caption.strip('"\'')
        if not caption.endswith("."):
            caption += "."
        return caption

    except Exception as e:
        print(f"[Captioner] Groq API error: {e}")
        return None


def generate_caption(tags: list, faces: list, person_names: dict = None) -> str:
    """
    Generate a caption from detected tags and faces (rule-based fallback).
    
    Args:
        tags: List of dicts with tag_name, confidence, category
        faces: List of face dicts with person_id
        person_names: Dict mapping person_id -> name
    
    Returns:
        A descriptive caption string
    """
    if person_names is None:
        person_names = {}

    # Extract tags by category
    scene_tags = [t["tag_name"] for t in tags if t.get("category") in ("scene", "nature", "beach", "city", "sunset", "landscape") and t["confidence"] > 0.2]
    object_tags = [t["tag_name"] for t in tags if t.get("category") in ("object", "food", "pets", "vehicles", "flowers", "technology", "wildlife") and t["confidence"] > 0.2]
    activity_tags = [t["tag_name"] for t in tags if t.get("category") in ("sports", "celebration", "travel") and t["confidence"] > 0.2]
    all_tag_names = [t["tag_name"] for t in tags if t["confidence"] > 0.15]

    # Get person names
    people = []
    for face in faces:
        pid = face.get("person_id")
        name = person_names.get(pid, "a person") if pid else "a person"
        if name != "Unknown":
            people.append(name)
        else:
            people.append("a person")

    # Build caption
    caption_parts = []

    if people:
        unique_people = list(dict.fromkeys(people))
        if len(unique_people) == 1:
            subject = unique_people[0]
        elif len(unique_people) == 2:
            subject = f"{unique_people[0]} and {unique_people[1]}"
        else:
            subject = f"{', '.join(unique_people[:-1])}, and {unique_people[-1]}"
        caption_parts.append(f"A photo of {subject}")
    else:
        caption_parts.append("A photo")

    if scene_tags:
        scene = scene_tags[0]
        caption_parts.append(f"with a {scene} scene")

    if object_tags:
        obj_str = " and ".join(object_tags[:2])
        caption_parts.append(f"featuring {obj_str}")

    if activity_tags:
        caption_parts.append(f"during {activity_tags[0]}")

    caption = " ".join(caption_parts)
    if not caption.endswith("."):
        caption += "."

    if len(caption) < 15 and all_tag_names:
        tags_str = ", ".join(all_tag_names[:3])
        caption = f"A photo containing {tags_str}."

    return caption


def generate_short_description(tags: list) -> str:
    """Generate a short one-line description from tags."""
    if not tags:
        return "An image"
    top_tags = sorted(tags, key=lambda t: t["confidence"], reverse=True)[:3]
    return ", ".join([t["tag_name"] for t in top_tags]).capitalize()
