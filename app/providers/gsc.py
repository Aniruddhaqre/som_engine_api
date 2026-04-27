# app/providers/gsc.py
from googleapiclient.discovery import build
from google.auth import default, impersonated_credentials
from datetime import datetime, timedelta
from app.schemas.som import GSCQuery
import logging

class GSCClient:
    def __init__(self, client_sa_email: str):
        print(f"Initializing GSC Client. Impersonating: {client_sa_email}")
        
        # 1. Base credentials (Your local env or Cloud Run identity)
        source_creds, _ = default()
        
        # 2. Impersonated credentials (The Client's identity)
        self.target_creds = impersonated_credentials.Credentials(
            source_credentials=source_creds,
            target_principal=client_sa_email,
            target_scopes=[
                "https://www.googleapis.com/auth/webmasters.readonly",
                "https://www.googleapis.com/auth/cloud-platform"
            ],
        )
        
        # 3. Build the GSC Service using the impersonated credentials
        self.service = build('searchconsole', 'v1', credentials=self.target_creds)

    def fetch_raw_data(self, site_url: str, days_back: int = 30, top_n = 50) -> list[GSCQuery]:
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days_back)
        
        request_body = {
            'startDate': start_date.strftime('%Y-%m-%d'),
            'endDate': end_date.strftime('%Y-%m-%d'),
            'dimensions': ['query', 'page'],
            'rowLimit': top_n, # Keeping it small for the test
            'aggregationType': 'auto'
        }
        
        print(f"Fetching data from GSC for property: {site_url}...")
        
        try:
            response = self.service.searchanalytics().query(
                siteUrl=site_url, body=request_body
            ).execute()
            
            rows = response.get('rows', [])
            print(f"Successfully retrieved {len(rows)} rows from GSC.")
            
            formatted_data = []
            for row in rows:
                keys = row.get('keys', [])
                if len(keys) == 2:
                    formatted_data.append(
                        GSCQuery(
                            query=keys[0],
                            page_url=keys[1],
                            clicks=row.get('clicks', 0),
                            impressions=row.get('impressions', 0),
                            ctr=row.get('ctr', 0),
                            position=row.get('position', 0)
                        )
                    )
            return formatted_data
            
        except Exception as e:
            print(f"Error fetching GSC data: {e}")
            return []