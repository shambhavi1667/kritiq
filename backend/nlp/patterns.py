import json
import os
from datetime import datetime, timedelta
from collections import defaultdict

def load_analyzed_reviews(path="data/analyzed_reviews.json"):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def group_by_category(reviews):
    groups = defaultdict(list)
    for r in reviews:
        groups[r.get("category", "other")].append(r)
    return dict(groups)

def group_by_app(reviews):
    groups = defaultdict(list)
    for r in reviews:
        groups[r.get("app", "unknown")].append(r)
    return dict(groups)

def detect_spikes(reviews, window_days=7):
    """
    Compare last window_days vs previous window_days
    Flag categories that increased significantly
    """
    now = datetime.now()
    recent_cutoff = now - timedelta(days=window_days)
    previous_cutoff = now - timedelta(days=window_days * 2)

    recent = defaultdict(int)
    previous = defaultdict(int)

    for r in reviews:
        try:
            date = datetime.strptime(r["date"], "%Y-%m-%d %H:%M:%S")
        except:
            continue

        category = r.get("category", "other")

        if date >= recent_cutoff:
            recent[category] += 1
        elif date >= previous_cutoff:
            previous[category] += 1

    spikes = []
    for category in recent:
        prev_count = previous.get(category, 0)
        curr_count = recent[category]

        if prev_count == 0:
            change_pct = 100
        else:
            change_pct = ((curr_count - prev_count) / prev_count) * 100

        if change_pct >= 50 or (prev_count == 0 and curr_count >= 5):
            spikes.append({
                "category": category,
                "previous_count": prev_count,
                "current_count": curr_count,
                "change_pct": round(change_pct, 1),
                "severity": "critical" if change_pct >= 100 else "high"
            })

    spikes.sort(key=lambda x: x["change_pct"], reverse=True)
    return spikes

def get_platform_health(reviews):
    """Overall platform health summary"""
    total = len(reviews)
    critical = sum(1 for r in reviews if r.get("severity") == "critical")
    high = sum(1 for r in reviews if r.get("severity") == "high")

    by_app = group_by_app(reviews)
    app_summary = {}
    for app, app_reviews in by_app.items():
        app_summary[app] = {
            "total_complaints": len(app_reviews),
            "critical": sum(1 for r in app_reviews if r.get("severity") == "critical"),
            "top_category": max(
                group_by_category(app_reviews),
                key=lambda c: len(group_by_category(app_reviews)[c])
            )
        }

    return {
        "total_bad_reviews": total,
        "critical_count": critical,
        "high_count": high,
        "health_score": round(100 - ((critical * 2 + high) / total * 100), 1) if total > 0 else 100,
        "by_app": app_summary
    }

def get_seller_summary(reviews, app_name):
    """Summary for a specific seller/app"""
    app_reviews = [r for r in reviews if r.get("app") == app_name]
    
    if not app_reviews:
        return {"error": f"No reviews found for {app_name}"}

    by_category = group_by_category(app_reviews)
    spikes = detect_spikes(app_reviews)

    return {
        "app": app_name,
        "total_complaints": len(app_reviews),
        "category_breakdown": {k: len(v) for k, v in by_category.items()},
        "spikes": spikes,
        "critical_reviews": [
            r for r in app_reviews if r.get("severity") == "critical"
        ]
    }

if __name__ == "__main__":
    reviews = load_analyzed_reviews()
    
    print("=== PLATFORM HEALTH ===")
    health = get_platform_health(reviews)
    print(json.dumps(health, indent=2))
    
    print("\n=== SPIKE DETECTION ===")
    spikes = detect_spikes(reviews)
    if spikes:
        for spike in spikes:
            print(f"⚠️  {spike['category'].upper()}: {spike['change_pct']}% increase ({spike['previous_count']} → {spike['current_count']})")
    else:
        print("No significant spikes detected")

    print("\n=== FLIPKART SELLER SUMMARY ===")
    summary = get_seller_summary(reviews, "flipkart")
    print(json.dumps(summary, indent=2))