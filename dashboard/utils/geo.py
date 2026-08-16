import requests

GEO_API_URL = "http://ip-api.com/json/"

STATE_TO_REGION = {
    "Gujarat": "Gujarat",
    "Maharashtra": "India",
    "Tamil Nadu": "India",
    "Karnataka": "India",
    "Delhi": "India",
    "Rajasthan": "India",
    "Uttar Pradesh": "India",
    "West Bengal": "India",
    "Telangana": "India",
    "Andhra Pradesh": "India",
    "Kerala": "India",
    "Punjab": "India",
    "Haryana": "India",
    "Madhya Pradesh": "India",
    "Bihar": "India",
    "Odisha": "India",
    "Assam": "India",
    "Jharkhand": "India",
    "Chhattisgarh": "India",
    "Himachal Pradesh": "India",
    "Uttarakhand": "India",
    "Goa": "India",
}

def get_user_region():
    try:
        resp = requests.get(GEO_API_URL, timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("status") == "success":
                region = data.get("regionName", "")
                country = data.get("country", "")
                if country == "India":
                    for state, mapped in STATE_TO_REGION.items():
                        if state in region:
                            return mapped
                    return "India"
                else:
                    return "World"
    except:
        pass
    return "World"

def get_region_emoji(region):
    emojis = {"Gujarat": "🏛️", "India": "🇮🇳", "World": "🌍"}
    return emojis.get(region, "🌍")

def get_region_display_name(region):
    names = {"Gujarat": "Gujarat, India 🏛️", "India": "India 🇮🇳", "World": "World 🌍"}
    return names.get(region, "🌍")