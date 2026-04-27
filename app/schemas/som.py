# app/schemas/som.py
from typing import List, Literal, Optional

from pydantic import BaseModel


# --- INTERNAL DATA STRUCTURES ---
# This is the exact class the GSC Client uses to format the raw Google data
class GSCQuery(BaseModel):
    query: str
    page_url: str  # Critical for Phase 5 (Vertex AI Comparison)
    clicks: int
    impressions: int
    ctr: float
    position: float


class ScoredQuery(BaseModel):
    query: str
    page_url: str
    cvm_score: float
    priority_tier: str
    clicks: int
    impressions: int


# --- API REQUEST & RESPONSE MODELS ---
class TargetSOMConfig(BaseModel):
    client_id: str
    site_url: str
    client_sa_email: str
    min_word_count: Optional[int] = 3
    brand_keywords: Optional[List[str]] = []  # Now optional
    # NEW: How many to return after scoring (Strictly 50, 100, or 200)
    analysis_limit: Literal[50, 100, 200] = 50
    days_back: int = 30
    top_n: int = 5000


class TargetSOMResponse(BaseModel):
    client_id: str
    site_url: str
    total_raw_queries_analyzed: int
    top_n_returned: int
    som_targets: List[ScoredQuery]
