import os
import requests
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.oauth2.credentials import Credentials
import instagrapi


def upload_to_youtube(video_path: str, title: str, description: str):
    """Upload to YouTube using OAuth 2.0 (requires token.json)."""
    try:
        SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
        creds = None
        if os.path.exists("token.json"):
            creds = Credentials.from_authorized_user_file("token.json", SCOPES)
        else:
            return {"error": "YouTube OAuth not configured. Run youtube_oauth_setup.py first."}

        youtube = build("youtube", "v3", credentials=creds)
        body = {
            "snippet": {
                "title": title[:100],
                "description": description[:500] + "\n\n#AI #News",
                "tags": ["news", "AI", "viral"],
                "categoryId": "25"  # News & Politics
            },
            "status": {"privacyStatus": "public"}
        }
        media = MediaFileUpload(video_path, chunksize=-1, resumable=True)
        request = youtube.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media
        )
        response = request.execute()
        return {"url": f"https://youtu.be/{response['id']}"}
    except Exception as e:
        return {"error": str(e)}


def upload_to_instagram(video_path: str, caption: str, username: str, password: str):
    """Upload to Instagram Reels using instagrapi."""
    try:
        client = instagrapi.Client()
        client.login(username, password)
        result = client.clip_upload(video_path, caption)
        return {"result": "Uploaded"}
    except Exception as e:
        return {"error": str(e)}


def upload_to_facebook(video_path: str, title: str, description: str, page_access_token: str):
    """Upload to Facebook using Graph API."""
    try:
        url = "https://graph.facebook.com/v18.0/me/videos"
        payload = {
            "title": title[:100],
            "description": description[:500],
            "access_token": page_access_token
        }
        files = {"source": open(video_path, "rb")}
        response = requests.post(url, data=payload, files=files)
        return response.json()
    except Exception as e:
        return {"error": str(e)}


def upload_all(video_path: str, article: dict, config: dict):
    """
    Upload to all configured platforms.
    config = {
        "youtube": True/False,
        "instagram": {"username": "...", "password": "..."},
        "facebook": {"page_access_token": "..."}
    }
    """
    title = article.get("title", "News Update")
    description = article.get("summary", "")[:200] + f"\n\nSource: {article.get('link', '')}"
    results = {"youtube": None, "instagram": None, "facebook": None}

    if config.get("youtube"):
        results["youtube"] = upload_to_youtube(video_path, title, description)

    if config.get("instagram"):
        ig = config["instagram"]
        if ig and ig.get("username") and ig.get("password"):
            results["instagram"] = upload_to_instagram(
                video_path, title, ig["username"], ig["password"]
            )

    if config.get("facebook"):
        fb = config["facebook"]
        if fb and fb.get("page_access_token"):
            results["facebook"] = upload_to_facebook(
                video_path, title, description, fb["page_access_token"]
            )

    return results