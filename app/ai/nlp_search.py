"""
DrishyaMitra AI Agent - NLP Search Engine

Parses natural language queries to extract structured filters,
then executes searches against the database.
"""
import re
from datetime import datetime, timedelta


# Intent patterns for the chatbot
GREETING_PATTERNS = [
    r"\b(hi|hello|hey|greetings|namaste)\b",
]

HELP_PATTERNS = [
    r"\b(help|how|what can you|commands|guide)\b",
]

STATS_PATTERNS = [
    r"\b(stats|statistics|how many|count|total)\b",
]

# Search keyword extraction patterns
PERSON_PATTERNS = [
    r"(?:photos?|pictures?|images?|pics?)\s+(?:of|with|featuring)\s+(\w+(?:\s+\w+)?)",
    r"(?:show|find|get|search)\s+(\w+(?:'s)?)\s+(?:photos?|pictures?|images?|pics?)",
    r"(\w+)\s+(?:at|in|on|during|with)",
]

SCENE_KEYWORDS = {
    "beach": ["beach", "sea", "ocean", "shore", "seashore", "coast", "seaside"],
    "mountain": ["mountain", "hill", "peak", "summit", "hiking", "trek"],
    "nature": ["nature", "outdoor", "garden", "park", "forest", "jungle", "tree", "green"],
    "city": ["city", "urban", "street", "building", "downtown", "town"],
    "indoor": ["indoor", "inside", "room", "home", "house", "office"],
    "food": ["food", "eating", "restaurant", "meal", "dinner", "lunch", "breakfast", "cooking"],
    "celebration": ["birthday", "party", "celebration", "wedding", "festival", "christmas", "diwali", "holi"],
    "pets": ["pet", "dog", "cat", "puppy", "kitten", "animal"],
    "sports": ["sport", "game", "playing", "cricket", "football", "soccer", "tennis", "swimming"],
    "vehicles": ["car", "bike", "motorcycle", "bus", "train", "vehicle", "drive", "driving"],
    "flowers": ["flower", "rose", "garden", "bloom", "bouquet"],
    "sunset": ["sunset", "sunrise", "evening", "dawn", "dusk"],
}

DATE_PATTERNS = [
    (r"from\s+(\d{4})", "year_from"),
    (r"in\s+(\d{4})", "year_exact"),
    (r"(\d{4})", "year_mentioned"),
    (r"(today)", "today"),
    (r"(yesterday)", "yesterday"),
    (r"(this\s+week)", "this_week"),
    (r"(this\s+month)", "this_month"),
    (r"(last\s+month)", "last_month"),
    (r"(last\s+year)", "last_year"),
]


def parse_query(query: str) -> dict:
    """
    Parse a natural language query into structured search filters.
    
    Args:
        query: Natural language search query
    
    Returns:
        Dict with keys: persons, tags, scene, date_from, date_to, raw_query
    """
    query_lower = query.lower().strip()

    filters = {
        "persons": [],
        "tags": [],
        "scene": None,
        "date_from": None,
        "date_to": None,
        "raw_query": query,
    }

    # Extract scene/category keywords
    for scene_name, keywords in SCENE_KEYWORDS.items():
        for keyword in keywords:
            if keyword in query_lower:
                filters["scene"] = scene_name
                filters["tags"].append(keyword)
                break
        if filters["scene"]:
            break

    # Extract date references
    now = datetime.utcnow()
    for pattern, date_type in DATE_PATTERNS:
        match = re.search(pattern, query_lower)
        if match:
            if date_type == "year_from" or date_type == "year_exact" or date_type == "year_mentioned":
                year = int(match.group(1))
                filters["date_from"] = datetime(year, 1, 1)
                filters["date_to"] = datetime(year, 12, 31)
            elif date_type == "today":
                filters["date_from"] = now.replace(hour=0, minute=0, second=0)
                filters["date_to"] = now
            elif date_type == "yesterday":
                yesterday = now - timedelta(days=1)
                filters["date_from"] = yesterday.replace(hour=0, minute=0, second=0)
                filters["date_to"] = yesterday.replace(hour=23, minute=59, second=59)
            elif date_type == "this_week":
                start = now - timedelta(days=now.weekday())
                filters["date_from"] = start.replace(hour=0, minute=0, second=0)
                filters["date_to"] = now
            elif date_type == "this_month":
                filters["date_from"] = now.replace(day=1, hour=0, minute=0, second=0)
                filters["date_to"] = now
            elif date_type == "last_month":
                first_this_month = now.replace(day=1)
                last_month_end = first_this_month - timedelta(days=1)
                last_month_start = last_month_end.replace(day=1)
                filters["date_from"] = last_month_start
                filters["date_to"] = last_month_end
            elif date_type == "last_year":
                filters["date_from"] = datetime(now.year - 1, 1, 1)
                filters["date_to"] = datetime(now.year - 1, 12, 31)
            break

    # Extract person names (words that don't match scene keywords and are capitalized in original)
    # Remove common stop words and scene keywords
    stop_words = {
        "show", "find", "get", "search", "me", "my", "the", "a", "an", "of", "at",
        "in", "on", "with", "from", "to", "and", "or", "all", "photos", "photo",
        "pictures", "picture", "images", "image", "pics", "pic", "please", "can",
        "you", "i", "want", "need", "like", "see", "give", "during", "taken",
    }
    all_scene_keywords = set()
    for keywords in SCENE_KEYWORDS.values():
        all_scene_keywords.update(keywords)

    words = query.split()
    for word in words:
        clean = re.sub(r"[^a-zA-Z]", "", word)
        if not clean:
            continue
        if clean.lower() in stop_words or clean.lower() in all_scene_keywords:
            continue
        # Check if the word starts with uppercase (likely a name)
        if clean[0].isupper() and len(clean) > 1:
            filters["persons"].append(clean)

    # Also extract additional tag-like words
    for word in query_lower.split():
        clean = re.sub(r"[^a-z]", "", word)
        if clean and clean not in stop_words and clean not in filters["tags"] and len(clean) > 2:
            if clean in all_scene_keywords:
                filters["tags"].append(clean)

    return filters


def detect_intent(query: str) -> str:
    """
    Detect the intent of a user message for the chatbot.
    
    Returns:
        One of: 'greeting', 'help', 'stats', 'search', 'unknown'
    """
    query_lower = query.lower().strip()

    for pattern in GREETING_PATTERNS:
        if re.search(pattern, query_lower):
            return "greeting"

    for pattern in HELP_PATTERNS:
        if re.search(pattern, query_lower):
            return "help"

    for pattern in STATS_PATTERNS:
        if re.search(pattern, query_lower):
            return "stats"

    # If it contains photo-related words, it's a search
    photo_words = ["photo", "picture", "image", "pic", "show", "find", "search", "get"]
    for word in photo_words:
        if word in query_lower:
            return "search"

    # Check for scene/object keywords
    all_keywords = set()
    for keywords in SCENE_KEYWORDS.values():
        all_keywords.update(keywords)
    
    for word in query_lower.split():
        if word in all_keywords:
            return "search"

    return "search"  # Default to search intent
