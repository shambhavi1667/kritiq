import json
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain.tools import tool
from langgraph.prebuilt import create_react_agent
from datetime import datetime

load_dotenv(r"C:\Users\HP\OneDrive\Desktop\Kritiq\.env")

import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from nlp.patterns import (
    load_analyzed_reviews,
    get_platform_health,
    get_seller_summary,
    detect_spikes,
    group_by_category
)

# ── Tools ────────────────────────────────────────────────────────────

@tool
def platform_health(dummy: str = "") -> str:
    """Get overall platform health score and app wise summary."""
    reviews = load_analyzed_reviews()
    health = get_platform_health(reviews)
    return json.dumps(health, indent=2)

@tool
def seller_report(app_name: str) -> str:
    """Get complaint summary for a specific app. Input must be one of: flipkart, amazon_india, meesho, myntra"""
    reviews = load_analyzed_reviews()
    summary = get_seller_summary(reviews, app_name.strip().lower())
    return json.dumps(summary, indent=2)

@tool
def spike_alerts(dummy: str = "") -> str:
    """Detect complaint categories that are spiking recently."""
    reviews = load_analyzed_reviews()
    spikes = detect_spikes(reviews)
    if not spikes:
        return "No significant spikes detected."
    return json.dumps(spikes, indent=2)

@tool
def critical_reviews(app_name: str) -> str:
    """Get critical severity reviews for a specific app. Input must be one of: flipkart, amazon_india, meesho, myntra"""
    reviews = load_analyzed_reviews()
    critical = [
        r for r in reviews
        if r.get("app") == app_name.strip().lower()
        and r.get("severity") == "critical"
    ]
    if not critical:
        return f"No critical reviews found for {app_name}"
    simplified = [{
        "review": r["review"],
        "category": r["category"],
        "summary": r["summary"],
        "date": r["date"]
    } for r in critical]
    return json.dumps(simplified, indent=2)

@tool
def seller_alert(app_name: str) -> str:
    """Draft an alert message for a seller about their top issues. Input must be one of: flipkart, amazon_india, meesho, myntra"""
    reviews = load_analyzed_reviews()
    summary = get_seller_summary(reviews, app_name.strip().lower())
    if "error" in summary:
        return summary["error"]
    top_category = max(
        summary["category_breakdown"],
        key=lambda c: summary["category_breakdown"][c]
    )
    top_count = summary["category_breakdown"][top_category]
    total = summary["total_complaints"]
    alert = f"""
--- SELLER ALERT: {app_name.upper()} ---
Date: {datetime.now().strftime("%Y-%m-%d")}
Total complaints: {total}
Top Issue: {top_category.replace('_', ' ').title()} ({top_count} complaints)
Critical Issues: {len(summary['critical_reviews'])}
Category Breakdown: {json.dumps(summary['category_breakdown'])}
Immediate action required on: {top_category.replace('_', ' ')}
--- END ALERT ---
"""
    return alert.strip()

@tool
def executive_report(dummy: str = "") -> str:
    """Generate a full executive report for the platform admin."""
    reviews = load_analyzed_reviews()
    health = get_platform_health(reviews)
    spikes = detect_spikes(reviews)
    report = f"""
=== KRITIQ PLATFORM REPORT ===
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M")}
Health Score: {health['health_score']}/100
Total complaints: {health['total_bad_reviews']}
Critical: {health['critical_count']} | High: {health['high_count']}
App Summary: {json.dumps(health['by_app'])}
Spikes: {json.dumps(spikes) if spikes else 'None'}
=== END REPORT ===
"""
    return report.strip()

# ── Agent setup ──────────────────────────────────────────────────────

def build_agent():
    llm = ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    temperature=0.2
)

    tools = [
        platform_health,
        seller_report,
        spike_alerts,
        critical_reviews,
        seller_alert,
        executive_report
    ]

    agent = create_react_agent(llm, tools)
    return agent

# ── Run ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Initializing Kritiq Agent...\n")
    agent = build_agent()

    queries = [
        "What is the overall platform health and which app has the most critical issues?",
        "Draft an alert for amazon_india seller about their top complaints.",
        "Generate a full executive report for the platform admin."
    ]

    for query in queries:
        print(f"\n{'='*60}")
        print(f"QUERY: {query}")
        print('='*60)
        result = agent.invoke({"messages": [{"role": "user", "content": query}]})
        final = result["messages"][-1].content
        print(f"\nFINAL ANSWER:\n{final}")