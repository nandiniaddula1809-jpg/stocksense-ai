"""
DrishyaMitra AI Agent - Image Classification Module

Uses Groq Vision API (Llama 3.2 Vision) for intelligent image classification.
Sends images to Groq and parses structured tag results.
"""
import base64
import json
import os
from PIL import Image
import io
from app.config import GROQ_API_KEY, GROQ_VISION_MODEL

# Lazy-loaded Groq client
_client = None


def _get_groq_client():
    """Get or create the Groq client."""
    global _client
    if _client is None:
        from groq import Groq
        _client = Groq(api_key=GROQ_API_KEY)
    return _client


def _encode_image_base64(image_path: str, max_size: int = 512) -> str:
    """
    Read an image, resize it for API efficiency, and return base64 string.
    """
    img = Image.open(image_path)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")

    # Resize to keep API costs low and speed high
    img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=80)
    return base64.standard_b64encode(buffer.getvalue()).decode("utf-8")


# Valid categories for mapping
VALID_CATEGORIES = [
    "nature", "beach", "city", "indoor", "food", "pets", "sports",
    "celebration", "vehicles", "flowers", "people", "sunset",
    "portrait", "landscape", "architecture", "art", "technology",
    "wildlife", "travel", "night", "object", "scene"
]


def classify_image(image_path: str) -> list:
    """
    Classify an image using Groq Vision API.

    Returns:
        List of dicts: [{tag_name, confidence, category}, ...]
    """
    try:
        client = _get_groq_client()
        image_b64 = _encode_image_base64(image_path)

        prompt = (
            "Analyze this image and identify all objects, scenes, and activities visible. "
            "Return ONLY a JSON array of objects, each with:\n"
            '- "tag_name": a short descriptive label (lowercase, e.g. "golden retriever", "beach", "sunset")\n'
            '- "confidence": a float between 0.0 and 1.0 indicating how confident you are\n'
            f'- "category": one of these categories: {", ".join(VALID_CATEGORIES)}\n\n'
            "Return 3-8 tags. Return ONLY the JSON array, no other text.\n"
            'Example: [{"tag_name": "dog", "confidence": 0.95, "category": "pets"}, '
            '{"tag_name": "park", "confidence": 0.8, "category": "nature"}]'
        )

        response = client.chat.completions.create(
            model=GROQ_VISION_MODEL,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}",
                            },
                        },
                    ],
                }
            ],
            temperature=0.3,
            max_completion_tokens=500,
        )

        result_text = response.choices[0].message.content.strip()

        # Parse JSON from response (handle markdown code blocks)
        if "```" in result_text:
            # Extract JSON from code block
            start = result_text.find("[")
            end = result_text.rfind("]") + 1
            if start >= 0 and end > start:
                result_text = result_text[start:end]
        
        tags = json.loads(result_text)

        # Validate and clean
        cleaned = []
        for tag in tags:
            if isinstance(tag, dict) and "tag_name" in tag:
                cleaned.append({
                    "tag_name": str(tag.get("tag_name", "")).lower().strip(),
                    "confidence": min(1.0, max(0.0, float(tag.get("confidence", 0.7)))),
                    "category": str(tag.get("category", "object")).lower().strip(),
                })
        
        return cleaned if cleaned else _fallback_classify(image_path)

    except json.JSONDecodeError as e:
        print(f"[Classifier] JSON parse error: {e}, raw: {result_text[:200]}")
        return _fallback_classify(image_path)
    except Exception as e:
        print(f"[Classifier] Groq API error: {e}")
        return _fallback_classify(image_path)


def _fallback_classify(image_path: str) -> list:
    """
    Fallback classification using basic image analysis when Groq API fails.
    """
    try:
        import numpy as np
        img = Image.open(image_path)
        if img.mode != "RGB":
            img = img.convert("RGB")

        width, height = img.size
        pixels = np.array(img)
        avg_color = pixels.mean(axis=(0, 1))
        tags = []

        r, g, b = avg_color[0], avg_color[1], avg_color[2]
        if b > 150 and g > 130 and r < 150:
            tags.append({"tag_name": "sky", "confidence": 0.7, "category": "nature"})
        if g > 140 and r < 140 and b < 140:
            tags.append({"tag_name": "nature", "confidence": 0.6, "category": "nature"})
        if r > 180 and g > 160 and b < 100:
            tags.append({"tag_name": "sunset", "confidence": 0.5, "category": "sunset"})

        brightness = np.mean(pixels)
        if brightness > 180:
            tags.append({"tag_name": "bright", "confidence": 0.6, "category": "scene"})
        elif brightness < 80:
            tags.append({"tag_name": "dark", "confidence": 0.6, "category": "scene"})

        ratio = width / height if height > 0 else 1
        if ratio > 1.5:
            tags.append({"tag_name": "landscape", "confidence": 0.5, "category": "landscape"})
        elif ratio < 0.7:
            tags.append({"tag_name": "portrait", "confidence": 0.5, "category": "portrait"})

        return tags if tags else [{"tag_name": "photo", "confidence": 0.5, "category": "object"}]
    except Exception:
        return [{"tag_name": "photo", "confidence": 0.5, "category": "object"}]


def get_all_categories() -> list:
    """Return all valid categories."""
    return VALID_CATEGORIES
