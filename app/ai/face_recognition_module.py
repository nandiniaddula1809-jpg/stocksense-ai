"""
DrishyaMitra AI Agent - Face Detection & Recognition Module

Uses OpenCV Haar cascades for face detection and a histogram-based
encoding approach for face matching (lightweight, no dlib dependency).
"""
import cv2
import numpy as np
import pickle
import os
from app.config import FACE_DETECTION_SCALE, FACE_DETECTION_MIN_NEIGHBORS, FACE_DETECTION_MIN_SIZE, FACE_MATCH_THRESHOLD

# Load Haar cascade for face detection
CASCADE_PATH = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)


def detect_faces(image_path: str) -> list:
    """
    Detect faces in an image using OpenCV Haar cascades.
    
    Returns:
        List of dicts with keys: x, y, w, h (bounding box)
    """
    img = cv2.imread(image_path)
    if img is None:
        return []

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.equalizeHist(gray)

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=FACE_DETECTION_SCALE,
        minNeighbors=FACE_DETECTION_MIN_NEIGHBORS,
        minSize=FACE_DETECTION_MIN_SIZE,
        flags=cv2.CASCADE_SCALE_IMAGE,
    )

    results = []
    for (x, y, w, h) in faces:
        results.append({"x": int(x), "y": int(y), "w": int(w), "h": int(h)})

    return results


def encode_face(image_path: str, bbox: dict) -> np.ndarray:
    """
    Create a face encoding using color histogram + LBP-like features.
    This is a lightweight alternative to dlib's 128-d encoding.
    
    Returns:
        numpy array encoding of the face region
    """
    img = cv2.imread(image_path)
    if img is None:
        return None

    x, y, w, h = bbox["x"], bbox["y"], bbox["w"], bbox["h"]
    
    # Add some padding
    pad = int(0.1 * max(w, h))
    y1 = max(0, y - pad)
    y2 = min(img.shape[0], y + h + pad)
    x1 = max(0, x - pad)
    x2 = min(img.shape[1], x + w + pad)
    
    face_roi = img[y1:y2, x1:x2]
    if face_roi.size == 0:
        return None

    # Resize to a standard size
    face_resized = cv2.resize(face_roi, (64, 64))

    # Compute color histograms for each channel
    features = []
    for channel in range(3):
        hist = cv2.calcHist([face_resized], [channel], None, [32], [0, 256])
        hist = cv2.normalize(hist, hist).flatten()
        features.extend(hist)

    # Compute grayscale texture features (simplified LBP)
    gray_face = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
    gray_hist = cv2.calcHist([gray_face], [0], None, [32], [0, 256])
    gray_hist = cv2.normalize(gray_hist, gray_hist).flatten()
    features.extend(gray_hist)

    return np.array(features, dtype=np.float32)


def serialize_encoding(encoding: np.ndarray) -> bytes:
    """Serialize a face encoding to bytes for storage."""
    return pickle.dumps(encoding)


def deserialize_encoding(data: bytes) -> np.ndarray:
    """Deserialize face encoding from bytes."""
    return pickle.loads(data)


def compare_faces(encoding1: np.ndarray, encoding2: np.ndarray) -> float:
    """
    Compare two face encodings using cosine similarity.
    
    Returns:
        Similarity score between 0 and 1 (higher = more similar)
    """
    if encoding1 is None or encoding2 is None:
        return 0.0

    dot = np.dot(encoding1, encoding2)
    norm1 = np.linalg.norm(encoding1)
    norm2 = np.linalg.norm(encoding2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    similarity = dot / (norm1 * norm2)
    return float(similarity)


def match_face(encoding: np.ndarray, known_encodings: list, threshold: float = None) -> tuple:
    """
    Match a face encoding against a list of known encodings.
    
    Args:
        encoding: The face encoding to match
        known_encodings: List of (person_id, encoding) tuples
        threshold: Similarity threshold (default from config)
    
    Returns:
        (person_id, similarity) if match found, else (None, 0.0)
    """
    if threshold is None:
        threshold = FACE_MATCH_THRESHOLD

    best_match_id = None
    best_similarity = 0.0

    for person_id, known_enc in known_encodings:
        similarity = compare_faces(encoding, known_enc)
        if similarity > best_similarity and similarity >= threshold:
            best_similarity = similarity
            best_match_id = person_id

    return best_match_id, best_similarity
