from textblob import TextBlob

def analyze_sentiment(title, summary):
    text = title + ". " + summary
    blob = TextBlob(text)
    score = blob.sentiment.polarity
    if score > 0.1:
        sentiment = "Positive"
    elif score < -0.1:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"
    return {"sentiment": sentiment, "sentiment_score": round(score, 4)}