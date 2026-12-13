"""
Backfill the `region` column for articles already in the database.

Kyun zaroori hai: `ALTER TABLE ... DEFAULT 'World'` ne purane saare articles ko "World" bana diya,
isliye Gujarat / Regional filters ko kuch nahi milta.

Isko `pages/` folder ke BAHAR rakho (e.g. scripts/backfill_region.py), warna Streamlit ise sidebar mein page bana deta hai.

Usage (project root se):
    python scripts/backfill_region.py            # dry run: sirf summary dikhata hai
    python scripts/backfill_region.py --apply    # backup banake DB update karta hai
"""
import re
import shutil
import sqlite3
import sys
from collections import Counter

DB_PATH = "data/news.db"

REGION_KEYWORDS = {
    "Gujarat": ["gujarat", "ahmedabad", "vadodara", "baroda", "surat", "rajkot", "gandhinagar", "bhavnagar", "jamnagar"],
    "Maharashtra": ["maharashtra", "mumbai", "pune", "nagpur", "nashik", "thane"],
    "Delhi": ["new delhi", "delhi"],
    "Karnataka": ["karnataka", "bengaluru", "bangalore", "mysuru", "mysore"],
    "Tamil Nadu": ["tamil nadu", "chennai", "coimbatore", "madurai"],
    "Kerala": ["kerala", "thiruvananthapuram", "kochi", "kozhikode"],
    "Telangana": ["telangana", "hyderabad"],
    "Andhra Pradesh": ["andhra pradesh", "andhra", "amaravati", "visakhapatnam"],
    "West Bengal": ["west bengal", "kolkata"],
    "Uttar Pradesh": ["uttar pradesh", "lucknow", "noida", "varanasi", "kanpur"],
    "Punjab": ["punjab", "ludhiana", "amritsar"],
    "Rajasthan": ["rajasthan", "jaipur", "jodhpur", "udaipur"],
    "Assam": ["assam", "guwahati"],
    "Bihar": ["bihar", "patna"],
    "Odisha": ["odisha", "bhubaneswar"],
    "Haryana": ["haryana", "gurugram", "gurgaon", "faridabad"],
    "Madhya Pradesh": ["madhya pradesh", "bhopal", "indore"],
    "Chhattisgarh": ["chhattisgarh", "raipur"],
    "Goa": ["goa", "panaji"],
    "Jharkhand": ["jharkhand", "ranchi"],
    "Himachal Pradesh": ["himachal", "shimla"],
    "Meghalaya": ["meghalaya", "shillong"],
    "Manipur": ["manipur", "imphal"],
    "Mizoram": ["mizoram", "aizawl"],
    "Nagaland": ["nagaland", "kohima"],
    "Sikkim": ["sikkim", "gangtok"],
    "Tripura": ["tripura", "agartala"],
    "Uttarakhand": ["uttarakhand", "dehradun"],
    "Jammu & Kashmir": ["jammu", "kashmir", "srinagar"],
    "Ladakh": ["ladakh", "leh"],
}

STATE_PATTERNS = {
    state: re.compile(r"\b(?:" + "|".join(re.escape(k) for k in kws) + r")\b", re.IGNORECASE)
    for state, kws in REGION_KEYWORDS.items()
}
INDIA_PATTERN = re.compile(
    r"\b(?:india|indian|modi|lok sabha|rajya sabha|isro|rupee|bjp|congress)\b", re.IGNORECASE
)
WORLD_PATTERN = re.compile(r"world|international", re.IGNORECASE)


def best_match(text):
    """State with the most keyword hits in `text`, else None."""
    if not text:
        return None
    counts = {s: len(p.findall(text)) for s, p in STATE_PATTERNS.items()}
    state, hits = max(counts.items(), key=lambda kv: kv[1])
    return state if hits else None


def detect_region(source, link, title, summary):
    """Feed name / URL sabse reliable hota hai, isliye pehle wahi dekho."""
    head = f"{source or ''} {link or ''}"
    region = best_match(head)
    if region:
        return region
    if WORLD_PATTERN.search(head):
        return "World"
    region = best_match(title) or best_match(summary)
    if region:
        return region
    if INDIA_PATTERN.search(f"{title or ''} {summary or ''} {head}"):
        return "India"
    return "World"


def main():
    apply = "--apply" in sys.argv
    conn = sqlite3.connect(DB_PATH)

    cols = [r[1] for r in conn.execute("PRAGMA table_info(articles)")]
    if "region" not in cols:
        conn.execute("ALTER TABLE articles ADD COLUMN region TEXT DEFAULT 'World'")

    rows = conn.execute(
        "SELECT id, source, link, title, summary FROM articles "
        "WHERE region IS NULL OR region = '' OR region = 'World'"
    ).fetchall()

    updates = [(detect_region(src, link, title, summary), art_id) for art_id, src, link, title, summary in rows]
    summary_counts = Counter(region for region, _ in updates)

    print(f"Articles to re-tag: {len(rows)}")
    for region, n in summary_counts.most_common():
        print(f"  {region:<18} {n}")

    if not apply:
        print("\nDry run only. Re-run with --apply to save.")
        conn.close()
        return

    shutil.copy(DB_PATH, DB_PATH + ".bak")
    conn.executemany("UPDATE articles SET region = ? WHERE id = ?", updates)
    conn.commit()
    conn.close()
    print(f"\n✅ Updated {len(updates)} rows. Backup saved at {DB_PATH}.bak")


if __name__ == "__main__":
    main()