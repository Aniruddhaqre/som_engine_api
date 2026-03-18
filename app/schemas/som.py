# app/schemas/som.py
from pydantic import BaseModel
from typing import List

# --- INTERNAL DATA STRUCTURES ---
# This is the exact class the GSC Client uses to format the raw Google data
class GSCQuery(BaseModel):
    query: str
    page_url: str             # Critical for Phase 5 (Vertex AI Comparison)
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
    site_url: str             # e.g., "sc-domain:client.com" or "https://client.com/"
    client_sa_email: str      # The Service Account your API will impersonate
    days_back: int = 30       
    top_n: int = 300          

class TargetSOMResponse(BaseModel):
    client_id: str
    site_url: str
    total_raw_queries_analyzed: int
    top_n_returned: int
    som_targets: List[ScoredQuery]