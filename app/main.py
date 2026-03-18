# app/main.py
from fastapi import FastAPI, Depends, HTTPException, Header
from dotenv import load_dotenv
import os
from app.schemas.som import TargetSOMConfig, TargetSOMResponse
from app.providers.gsc import GSCClient
from app.services.cvm_logic import CVMEngine

# Load variables from the .env file
load_dotenv()

cvm_engine = CVMEngine()

# Initialize the API
app = FastAPI(
    title="AstroCore SOM Engine",
    description="Private AI Observability and Scoring Engine",
    version="1.0.0"
)

# --- SECURITY GATEWAY ---
# This ensures only authorized clients (like your office pipeline) can call the engine
API_KEY = os.getenv("ASTROCORE_SECRET_KEY")

async def verify_api_key(x_api_key: str = Header(None)):
    if not x_api_key or x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Unauthorized: Invalid or missing API Key")
    return x_api_key

# --- HEALTH CHECK ---
@app.get("/", tags=["System"])
async def root():
    return {"status": "online", "engine": "AstroCore V1"}

# --- SECURE TEST ENDPOINT ---
@app.get("/v1/ping", dependencies=[Depends(verify_api_key)], tags=["System"])
async def secure_ping():
    return {"message": "Authentication successful. AstroCore is ready."}


@app.post("/v1/generate-som-targets", dependencies=[Depends(verify_api_key)], response_model=TargetSOMResponse, tags=["Orchestration"])
async def generate_som_targets(payload: TargetSOMConfig):
    """
    End-to-end Phase 1: Connects to Client GSC, downloads data, and runs proprietary scoring.
    """
    try:
        # 1. Initialize the GSC client via Impersonation
        gsc_provider = GSCClient(client_sa_email=payload.client_sa_email)
    except Exception as e:
        raise HTTPException(status_code=403, detail=f"Failed to impersonate client service account. Error: {str(e)}")

    # 2. Fetch the raw data
    raw_gsc_data = gsc_provider.fetch_raw_data(
        site_url=payload.site_url, 
        days_back=payload.days_back,
        top_n=payload.top_n
    )
    
    if not raw_gsc_data:
        raise HTTPException(status_code=404, detail="No data retrieved. Verify the site_url and permissions.")

    # 3. Score all the data using the proprietary CVM engine
    scored_data = cvm_engine.score_queries(raw_gsc_data)
    
    # 4. Slice to only the top_N requested by the client
    top_targets = scored_data[:payload.top_n]
    
    # 5. Return the abstract, finalized list matching TargetSOMResponse
    return TargetSOMResponse(
        client_id=payload.client_id,
        site_url=payload.site_url,
        total_raw_queries_analyzed=len(raw_gsc_data),
        top_n_returned=len(top_targets),
        som_targets=top_targets
    )