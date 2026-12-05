import json
import os
from groq import Groq
from dotenv import load_dotenv
import time

load_dotenv("../.env")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

CATEGORIES = [
    "delivery",
    "product_quality", 
    "packaging",
    "wrong_item",
    "customer_service",
    "payment",
    "app_issue",
    "other"
]

def is_bad_review(review: dict) -> bool:
    return review.get("rating", 5) <= 2

def filter_bad_reviews(reviews: list) -> list:
    bad = [
        r for r in reviews
        if is_bad_review(r) and len(r.get("review", "").strip()) >= 15
    ]
    print(f"✓ Filtered {len(bad)} bad reviews from {len(reviews)} total")
    return bad

def analyze_review(review_text: str) -> dict:
    prompt = f"""
You are an e-commerce review analyzer.

Analyze this customer review and return ONLY a JSON object with these fields:
- sentiment_score: float between 0 and 1 (0 = very negative, 1 = very positive)
- category: one of {CATEGORIES}
- language: detected language (english, hindi, hinglish, kannada, telugu, other)
- summary: one line summary of the complaint in english
- severity: one of [low, medium, high, critical]
- keywords: list of 3-5 key complaint words

Review: "{review_text}"

Return ONLY the JSON. No explanation. No markdown.
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1
    )

    raw = response.choices[0].message.content.strip()

    try:
        return json.loads(raw)
    except:
        return {
            "sentiment_score": 0.5,
            "category": "other",
            "language": "unknown",
            "summary": review_text[:100],
            "severity": "low",
            "keywords": []
        }

def process_reviews(reviews: list) -> list:
    processed = []
    
    partial_path = "data/partial_analyzed.json"
    if os.path.exists(partial_path):
        with open(partial_path, "r", encoding="utf-8") as f:
            processed = json.load(f)
        print(f"Resuming from {len(processed)} already processed reviews\n")

    already_done = {r["review_id"] for r in processed}
    remaining = [r for r in reviews if r["review_id"] not in already_done]

    for i, review in enumerate(remaining):
        print(f"Processing {len(processed)+1}/{len(reviews)}: {review['review'][:50]}...")

        for attempt in range(3):
            try:
                analysis = analyze_review(review["review"])
                processed.append({**review, **analysis})
                
                if len(processed) % 10 == 0:
                    with open(partial_path, "w", encoding="utf-8") as f:
                        json.dump(processed, f, ensure_ascii=False, indent=2)
                break

            except Exception as e:
                print(f"  Attempt {attempt+1} failed: {e}")
                time.sleep(3)
                if attempt == 2:
                    print(f"  Skipping after 3 failed attempts")

    if os.path.exists(partial_path):
        os.remove(partial_path)

    return processed

def run_pipeline(input_file: str):
    with open(input_file, "r", encoding="utf-8") as f:
        all_reviews = json.load(f)

    # Step 1 - filter bad reviews
    bad_reviews = filter_bad_reviews(all_reviews)

    # Step 2 - analyze each one
    print(f"\nAnalyzing {len(bad_reviews)} bad reviews...\n")
    processed = process_reviews(bad_reviews)

    # Step 3 - save
    os.makedirs("data", exist_ok=True)
    output_path = "data/analyzed_reviews.json"

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(processed, f, ensure_ascii=False, indent=2)

    print(f"\n✓ Done. Saved to {output_path}")
    return processed

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        # auto find latest raw file
        files = [f for f in os.listdir("data") if f.startswith("raw_reviews")]
        if not files:
            print("No raw review files found in data/")
            sys.exit(1)
        latest = sorted(files)[-1]
        input_file = f"data/{latest}"
    else:
        input_file = sys.argv[1]

    print(f"Using: {input_file}\n")
    run_pipeline(input_file)