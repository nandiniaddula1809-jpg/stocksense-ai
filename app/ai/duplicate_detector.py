"""
DrishyaMitra AI Agent - Duplicate Photo Detection Module

Uses perceptual hashing (average hash + difference hash) to detect
duplicate or near-duplicate images.
"""
import imagehash
from PIL import Image
from app.config import DUPLICATE_HASH_THRESHOLD


def compute_hash(image_path: str) -> str:
    """
    Compute a combined perceptual hash for an image.
    Uses both average hash and difference hash for robustness.
    
    Returns:
        String representation of the combined hash
    """
    try:
        img = Image.open(image_path)

        # Compute average hash
        ahash = imagehash.average_hash(img, hash_size=8)

        # Compute difference hash
        dhash = imagehash.dhash(img, hash_size=8)

        # Combine hashes as string
        return f"{ahash}|{dhash}"
    except Exception as e:
        print(f"Hash computation error for {image_path}: {e}")
        return None


def hash_distance(hash1: str, hash2: str) -> int:
    """
    Calculate the hamming distance between two combined hashes.
    Lower distance = more similar images.
    
    Returns:
        Combined hamming distance (0 = identical)
    """
    try:
        parts1 = hash1.split("|")
        parts2 = hash2.split("|")

        ahash1 = imagehash.hex_to_hash(parts1[0])
        ahash2 = imagehash.hex_to_hash(parts2[0])

        dhash1 = imagehash.hex_to_hash(parts1[1])
        dhash2 = imagehash.hex_to_hash(parts2[1])

        # Average the two distances
        dist = (ahash1 - ahash2 + dhash1 - dhash2) / 2
        return int(dist)
    except Exception:
        return 999  # Large distance on error


def find_duplicates(photos: list, threshold: int = None) -> list:
    """
    Find groups of duplicate/similar photos.
    
    Args:
        photos: List of dicts with keys: id, perceptual_hash
        threshold: Maximum hash distance to consider duplicates
    
    Returns:
        List of groups (each group is a list of photo dicts)
    """
    if threshold is None:
        threshold = DUPLICATE_HASH_THRESHOLD

    # Filter photos with valid hashes
    valid_photos = [p for p in photos if p.get("perceptual_hash")]

    if len(valid_photos) < 2:
        return []

    # Union-Find for grouping
    parent = {p["id"]: p["id"] for p in valid_photos}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        px, py = find(x), find(y)
        if px != py:
            parent[px] = py

    # Compare all pairs
    for i in range(len(valid_photos)):
        for j in range(i + 1, len(valid_photos)):
            dist = hash_distance(
                valid_photos[i]["perceptual_hash"],
                valid_photos[j]["perceptual_hash"],
            )
            if dist <= threshold:
                union(valid_photos[i]["id"], valid_photos[j]["id"])

    # Group by root parent
    groups = {}
    for p in valid_photos:
        root = find(p["id"])
        if root not in groups:
            groups[root] = []
        groups[root].append(p)

    # Only return groups with more than one photo
    return [group for group in groups.values() if len(group) > 1]
