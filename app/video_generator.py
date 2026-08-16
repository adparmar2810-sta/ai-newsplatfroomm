import os
import requests
import tempfile
import random
from moviepy.editor import *
from moviepy.video.fx.all import fadein, fadeout
from PIL import Image, ImageDraw, ImageFont
import numpy as np

# TTS: Edge‑TTS → pyttsx3 → silent
def text_to_speech(text: str, output_path: str):
    # Try Edge‑TTS
    try:
        payload = {
            "text": text,
            "voice": "en-US-JennyNeural",
            "rate": "+10%",
            "pitch": "+0%"
        }
        response = requests.post(
            "https://api.edge-tts.com/api/v1/tts",
            json=payload,
            timeout=10
        )
        if response.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(response.content)
            return output_path
    except Exception as e:
        print(f"[TTS] Edge-TTS failed: {e}")

    # Fallback: pyttsx3
    try:
        import pyttsx3
        import time
        engine = pyttsx3.init()
        engine.setProperty('rate', 180)  # Slightly faster
        engine.save_to_file(text, output_path)
        engine.runAndWait()
        time.sleep(1)
        return output_path
    except Exception as e:
        print(f"[TTS] pyttsx3 failed: {e}")

    # Silent fallback
    try:
        import wave
        with wave.open(output_path, 'w') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(44100)
            wf.writeframes(np.zeros(44100 * 10, dtype=np.int16).tobytes())
        return output_path
    except:
        raise Exception("All TTS methods failed")

# Category colors (more vibrant)
def get_category_style(category):
    styles = {
        "Politics": {"bg1": (25, 25, 80), "bg2": (60, 30, 40), "accent": (220, 50, 50), "icon": "🏛️"},
        "Technology": {"bg1": (10, 20, 60), "bg2": (20, 50, 80), "accent": (50, 150, 255), "icon": "💻"},
        "Sports": {"bg1": (20, 60, 20), "bg2": (40, 80, 30), "accent": (255, 200, 50), "icon": "⚽"},
        "Business": {"bg1": (40, 30, 20), "bg2": (60, 50, 30), "accent": (100, 200, 100), "icon": "📈"},
        "Health": {"bg1": (30, 50, 30), "bg2": (50, 70, 40), "accent": (50, 200, 150), "icon": "❤️"},
        "Science": {"bg1": (20, 30, 70), "bg2": (40, 40, 90), "accent": (150, 100, 255), "icon": "🔬"},
        "Entertainment": {"bg1": (60, 20, 40), "bg2": (80, 30, 60), "accent": (255, 100, 200), "icon": "🎬"},
        "World": {"bg1": (30, 30, 30), "bg2": (50, 50, 50), "accent": (200, 200, 200), "icon": "🌍"}
    }
    return styles.get(category, styles["World"])

def create_background_with_gradient(width, height, color1, color2):
    """Create a gradient background image."""
    img = Image.new("RGB", (width, height), color=color1)
    for y in range(height):
        factor = y / height
        r = int(color1[0] + (color2[0] - color1[0]) * factor)
        g = int(color1[1] + (color2[1] - color1[1]) * factor)
        b = int(color1[2] + (color2[2] - color1[2]) * factor)
        for x in range(width):
            img.putpixel((x, y), (r, g, b))
    return img

def generate_video(article: dict, watermark_text: str = "AI News", output_path: str = "output.mp4"):
    try:
        category = article.get("category") or "World"
        style = get_category_style(category)
        bg1 = style["bg1"]
        bg2 = style["bg2"]
        accent = style["accent"]
        icon = style["icon"]

        title = article.get("title", "News Update")
        summary = article.get("summary", "")

        # Build script (keep under 70 words)
        script = title + "\n\n"
        if summary:
            sentences = summary.split(".")[:2]
            script += ". ".join(sentences)
        else:
            script += "No summary available."

        words = script.split()
        if len(words) > 70:
            script = " ".join(words[:70]) + "..."

        # Generate TTS audio
        audio_temp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
        text_to_speech(script, audio_temp)
        audio = AudioFileClip(audio_temp)
        if audio.duration > 58:
            audio = audio.subclip(0, 58)
        duration = audio.duration

        # Create gradient background
        img = create_background_with_gradient(1080, 1920, bg1, bg2)
        draw = ImageDraw.Draw(img)

        # Load fonts with fallback
        try:
            title_font = ImageFont.truetype("arial.ttf", 90)
            body_font = ImageFont.truetype("arial.ttf", 55)
            small_font = ImageFont.truetype("arial.ttf", 45)
            badge_font = ImageFont.truetype("arial.ttf", 35)
        except:
            title_font = ImageFont.load_default()
            body_font = ImageFont.load_default()
            small_font = ImageFont.load_default()
            badge_font = ImageFont.load_default()

        # 1. Category Badge with icon
        badge_text = f"{icon}  {category.upper()}"
        # Add a semi-transparent badge background
        badge_bbox = draw.textbbox((0, 0), badge_text, font=badge_font)
        badge_w = badge_bbox[2] - badge_bbox[0] + 40
        badge_h = badge_bbox[3] - badge_bbox[1] + 20
        badge_x, badge_y = 60, 60
        draw.rectangle([badge_x, badge_y, badge_x + badge_w, badge_y + badge_h], fill=(0, 0, 0, 150))
        draw.text((badge_x + 20, badge_y + 10), badge_text, fill=accent, font=badge_font)

        # 2. Title with shadow
        title_text = title[:55] + "..." if len(title) > 55 else title
        # Shadow
        draw.text((542, 402), title_text, fill=(0, 0, 0, 100), anchor="mm", font=title_font)
        # Main title
        draw.text((540, 400), title_text, fill="white", anchor="mm", font=title_font)

        # 3. Bullet points with animated-style presentation
        y_start = 850
        points = [s.strip() for s in summary.split(".") if s.strip()][:2]
        if not points:
            points = ["Read the full article for details."]
        for i, point in enumerate(points):
            if len(point) > 75:
                point = point[:72] + "..."
            # Draw bullet point with accent color
            draw.text((300, y_start + i*130), "▸", fill=accent, font=body_font)
            draw.text((350, y_start + i*130), point, fill="#EEEEEE", anchor="lm", font=body_font)

        # 4. Subtle decorative line
        draw.line([(200, 750), (880, 750)], fill=accent, width=2)

        # 5. Watermark (bottom-right)
        draw.text((1040, 1880), f"© {watermark_text}", fill=(255, 255, 255, 200), anchor="rs", font=small_font)

        # 6. Progress bar style indicator at bottom
        draw.rectangle([(100, 1860), (980, 1860)], fill=(50, 50, 50))
        draw.rectangle([(100, 1860), (400, 1860)], fill=accent)

        # Save image
        img_path = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
        img.save(img_path)

        # Create video clip
        clip = ImageClip(img_path, duration=duration)
        clip = clip.set_audio(audio)

        # Fade in/out
        fade_duration = 0.5
        clip = clip.fx(fadein, fade_duration).fx(fadeout, fade_duration)

        # Subtitles with better style
        subtitle_text = script.split("\n")[0]
        sub_img = Image.new("RGBA", (1000, 160), (0, 0, 0, 180))
        draw_sub = ImageDraw.Draw(sub_img)
        try:
            sub_font = ImageFont.truetype("arial.ttf", 50)
        except:
            sub_font = ImageFont.load_default()
        bbox = draw_sub.textbbox((0, 0), subtitle_text, font=sub_font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (1000 - text_width) // 2
        y = (160 - text_height) // 2
        draw_sub.text((x, y), subtitle_text, fill="white", font=sub_font)

        sub_img_path = tempfile.NamedTemporaryFile(suffix=".png", delete=False).name
        sub_img.save(sub_img_path)

        sub_clip = ImageClip(sub_img_path, duration=duration)
        sub_clip = sub_clip.set_position(('center', 1550))

        # Composite
        final = CompositeVideoClip([clip, sub_clip])

        if final.duration > 58:
            final = final.subclip(0, 58)

        final.write_videofile(
            output_path,
            fps=24,
            codec="libx264",
            audio_codec="aac",
            threads=4,
            verbose=False,
            logger=None
        )

        # Cleanup
        os.unlink(audio_temp)
        os.unlink(img_path)
        os.unlink(sub_img_path)
        return output_path

    except Exception as e:
        try:
            if 'audio_temp' in locals() and os.path.exists(audio_temp):
                os.unlink(audio_temp)
            if 'img_path' in locals() and os.path.exists(img_path):
                os.unlink(img_path)
            if 'sub_img_path' in locals() and os.path.exists(sub_img_path):
                os.unlink(sub_img_path)
        except:
            pass
        raise Exception(f"Video generation failed: {str(e)}")