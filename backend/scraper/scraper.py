from google_play_scraper import reviews, Sort
from langdetect import detect
import json
import os
from datetime import datetime

# Apps to scrape - Indian e-commerce apps
APPS = {
    "flipkart": "com.flipkart.android",
    "amazon_india": "in.amazon.mShop.android.shopping",
    "meesho": "com.meesho.supply",
    "myntra": "com.myntra.android"
}

def detect_language(text):
    try:
        return detect(text)
    except:
        return "unknown"

def scrape_reviews(app_name, app_id, count=200):
    print(f"Scraping {app_name}...")
    
    result, _ = reviews(
        app_id,
        lang='en',
        country='in',
        sort=Sort.NEWEST,
        count=count
    )
    
    processed = []
    
    for r in result:
        review_text = r.get("content", "")
        
        if not review_text:
            continue
        
        processed.append({
            "app": app_name,
            "review_id": r.get("reviewId"),
            "username": r.get("userName"),
            "rating": r.get("score"),
            "review": review_text,
            "language": detect_language(review_text),
            "thumbs_up": r.get("thumbsUpCount"),
            "date": r.get("at").strftime("%Y-%m-%d %H:%M:%S") if r.get("at") else None,
            "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
    
    return processed

def scrape_all(count_per_app=200):
    all_reviews = []
    
    for app_name, app_id in APPS.items():
        try:
            app_reviews = scrape_reviews(app_name, app_id, count_per_app)
            all_reviews.extend(app_reviews)
            print(f"✓ {app_name}: {len(app_reviews)} reviews scraped")
        except Exception as e:
            print(f"✗ {app_name} failed: {e}")
    
    # Save to JSON
    os.makedirs("data", exist_ok=True)
    output_path = f"data/raw_reviews_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_reviews, f, ensure_ascii=False, indent=2)
    
    print(f"\n✓ Total: {len(all_reviews)} reviews saved to {output_path}")
    return all_reviews

if __name__ == "__main__":
    scrape_all(count_per_app=200)