# app/tagger.py – simple keyword-based tagging (no API calls)

CATEGORIES = {
    "politics": "Politics",
    "election": "Politics",
    "govt": "Politics",
    "minister": "Politics",
    "technology": "Technology",
    "tech": "Technology",
    "software": "Technology",
    "ai": "Technology",
    "business": "Business",
    "finance": "Business",
    "market": "Business",
    "sports": "Sports",
    "football": "Sports",
    "cricket": "Sports",
    "health": "Health",
    "medical": "Health",
    "disease": "Health",
    "science": "Science",
    "space": "Science",
    "environment": "Environment",
    "climate": "Environment",
    "crime": "Crime",
    "murder": "Crime",
    "attack": "Crime",
}

def tag_article(title: str, summary: str) -> str:
    text = (title + " " + summary).lower()
    for keyword, category in CATEGORIES.items():
        if keyword in text:
            return category
    return "General"