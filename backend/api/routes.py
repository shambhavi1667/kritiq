from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nlp.patterns import (
    load_analyzed_reviews,
    get_platform_health,
    get_seller_summary,
    detect_spikes,
    group_by_category
)
from agent.kritiq_agent import build_agent

app = FastAPI(title="Kritiq API", version="1.0.0")

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"]
)

# Load agent once at startup
agent = None

@app.on_event("startup")
async def startup():
    global agent
    agent = build_agent()
    print("Kritiq Agent initialized")

# ── Models ───────────────────────────────────────────────────────────

class AgentQuery(BaseModel):
    query: str

# ── Platform endpoints ───────────────────────────────────────────────

@app.get("/")
def root():
    return {"message": "Kritiq API is running", "version": "1.0.0"}

@app.get("/platform/health")
def platform_health():
    reviews = load_analyzed_reviews()
    return get_platform_health(reviews)

@app.get("/platform/spikes")
def platform_spikes():
    reviews = load_analyzed_reviews()
    spikes = detect_spikes(reviews)
    return {"spikes": spikes}

@app.get("/platform/categories")
def platform_categories():
    reviews = load_analyzed_reviews()
    by_category = group_by_category(reviews)
    return {
        category: len(items)
        for category, items in by_category.items()
    }

# ── Seller endpoints ─────────────────────────────────────────────────

@app.get("/seller/{app_name}")
def seller_summary(app_name: str):
    valid_apps = ["flipkart", "amazon_india", "meesho", "myntra"]
    if app_name not in valid_apps:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid app. Choose from: {valid_apps}"
        )
    reviews = load_analyzed_reviews()
    return get_seller_summary(reviews, app_name)

@app.get("/seller/{app_name}/critical")
def seller_critical(app_name: str):
    reviews = load_analyzed_reviews()
    critical = [
        r for r in reviews
        if r.get("app") == app_name
        and r.get("severity") == "critical"
    ]
    return {"app": app_name, "critical_count": len(critical), "reviews": critical}

@app.get("/seller/{app_name}/categories")
def seller_categories(app_name: str):
    reviews = load_analyzed_reviews()
    app_reviews = [r for r in reviews if r.get("app") == app_name]
    by_category = group_by_category(app_reviews)
    return {
        "app": app_name,
        "categories": {k: len(v) for k, v in by_category.items()}
    }

# ── Reviews endpoints ────────────────────────────────────────────────

@app.get("/reviews/all")
def all_reviews():
    reviews = load_analyzed_reviews()
    return {"total": len(reviews), "reviews": reviews}

@app.get("/reviews/severity/{level}")
def reviews_by_severity(level: str):
    valid = ["low", "medium", "high", "critical"]
    if level not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid severity. Choose from: {valid}")
    reviews = load_analyzed_reviews()
    filtered = [r for r in reviews if r.get("severity") == level]
    return {"severity": level, "count": len(filtered), "reviews": filtered}

# ── Agent endpoint ───────────────────────────────────────────────────

@app.post("/agent/query")
def agent_query(body: AgentQuery):
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    result = agent.invoke({
        "messages": [{"role": "user", "content": body.query}]
    })
    return {"query": body.query, "response": result["messages"][-1].content}