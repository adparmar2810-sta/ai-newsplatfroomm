def categorize_article(title, summary):
    text = (title + " " + summary).lower()
    if any(w in text for w in ["politics", "election", "government", "minister"]):
        return "Politics"
    if any(w in text for w in ["tech", "ai", "software", "startup"]):
        return "Technology"
    if any(w in text for w in ["sport", "cricket", "football", "match"]):
        return "Sports"
    if any(w in text for w in ["business", "market", "finance", "economy"]):
        return "Business"
    if any(w in text for w in ["health", "hospital", "disease", "vaccine"]):
        return "Health"
    return "World"