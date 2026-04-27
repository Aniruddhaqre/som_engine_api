# app/main.py
import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException

from app.providers.gsc import GSCClient
from app.schemas.serp import CitationCheckRequest, CitationCheckResponse
from app.schemas.som import TargetSOMConfig, TargetSOMResponse
from app.services.cvm_logic import CVMEngine
from app.services.serp_client import DataForSEOEngine

# Load variables from the .env file
load_dotenv()

cvm_engine = CVMEngine()
dfs_engine = DataForSEOEngine()

# Initialize the API
app = FastAPI(
    title="AstroCore SOM Engine",
    description="Private AI Observability and Scoring Engine",
    version="1.0.0",
)

# --- SECURITY GATEWAY ---
# This ensures only authorized clients (like your office pipeline) can call the engine
API_KEY = os.getenv("ASTROCORE_SECRET_KEY")


async def verify_api_key(x_api_key: str = Header(None)):
    if not x_api_key or x_api_key != API_KEY:
        raise HTTPException(
            status_code=403, detail="Unauthorized: Invalid or missing API Key"
        )
    return x_api_key


# --- HEALTH CHECK ---
@app.get("/", tags=["System"])
async def root():
    return {"status": "online", "engine": "AstroCore V1"}


# --- SECURE TEST ENDPOINT ---
@app.get("/v1/ping", dependencies=[Depends(verify_api_key)], tags=["System"])
async def secure_ping():
    return {"message": "Authentication successful. AstroCore is ready."}


# app/main.py


@app.post(
    "/v1/generate-som-targets",
    dependencies=[Depends(verify_api_key)],
    response_model=TargetSOMResponse,
    tags=["Orchestration"],
)
async def generate_som_targets(payload: TargetSOMConfig):
    """
    End-to-end Phase 1:
    1. Impersonates Client Service Account.
    2. Fetches raw GSC performance data (Query + Page).
    3. Filters for long-tail queries (Word count >= min_word_count).
    4. Filters out Branded queries (auto-detected + manual).
    5. Scores remaining queries using proprietary CVM logic.
    6. Returns Top N high-value targets for AI Citation tracking.
    """
    try:
        # 1. Initialize the GSC client via Impersonation
        gsc_provider = GSCClient(client_sa_email=payload.client_sa_email)
    except Exception as e:
        raise HTTPException(
            status_code=403,
            detail=f"Identity Handshake Failed: Unable to impersonate {payload.client_sa_email}. Error: {str(e)}",
        )

    # 2. Fetch raw data
    raw_gsc_data = gsc_provider.fetch_raw_data(
        site_url=payload.site_url, days_back=payload.days_back, top_n=payload.top_n
    )

    if not raw_gsc_data:
        raise HTTPException(
            status_code=404,
            detail="No data retrieved. Verify the site_url is exact and GSC permissions are active.",
        )

    # 3. Filter for long-tail keywords (Word length filter)
    # Defaulting to 4 if you chose not to add it to the schema yet
    min_words = getattr(payload, "min_word_count", 3)

    long_tail_data = []
    for item in raw_gsc_data:
        # Note: Adjust 'query' depending on whether 'item' is a dict or an object
        query_string = item.query if hasattr(item, "query") else item.get("query", "")

        # Split by whitespace and check length
        if len(query_string.split()) >= min_words:
            long_tail_data.append(item)

    # 4. Score all the data using the proprietary CVM engine + Automated Brand Filtering
    scored_data = cvm_engine.score_queries(
        queries=long_tail_data,  # <-- Pass the filtered list here
        site_url=payload.site_url,
        manual_brands=payload.brand_keywords,
    )

    # 5. Slice using the NEW analysis_limit (50, 100, or 200)
    top_targets = scored_data[: payload.analysis_limit]

    # 6. Return the finalized list
    return TargetSOMResponse(
        client_id=payload.client_id,
        site_url=payload.site_url,
        total_raw_queries_analyzed=len(raw_gsc_data),
        top_n_returned=len(top_targets),
        som_targets=top_targets,
    )


@app.post(
    "/v1/check-aio-citations",
    dependencies=[Depends(verify_api_key)],
    response_model=CitationCheckResponse,
    tags=["Observability"],
)
async def check_aio_citations(payload: CitationCheckRequest):
    """
    Phase 2: Takes targeted queries, hits DataForSEO in a single batch,
    and calculates Share of Model.
    """

    # Check if payload exceeds DFS limits (100 per post)
    if len(payload.target_queries) > 100:
        raise HTTPException(
            status_code=400, detail="DataForSEO limit is 100 queries per batch."
        )

    raw_results = await dfs_engine.batch_check_queries(
        queries=payload.target_queries, target_url=payload.site_url
    )

    successful_citations = sum(1 for r in raw_results if r["client_cited"])

    return CitationCheckResponse(
        client_id=payload.client_id,
        total_checked=len(payload.target_queries),
        successful_citations=successful_citations,
        results=raw_results,
    )
