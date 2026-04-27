from typing import List, Optional

from pydantic import BaseModel


class CitationCheckRequest(BaseModel):
    client_id: str
    site_url: str
    # Pass the keywords generated from Phase 1
    target_queries: List[str]


class CitationResult(BaseModel):
    query: str
    aio_triggered: bool
    client_cited: bool
    cvm_score: int  # We assign 10 if cited, 0 if not
    top_3_competitor_urls: List[str] = []


class CitationCheckResponse(BaseModel):
    client_id: str
    total_checked: int
    successful_citations: int
    results: List[CitationResult]
