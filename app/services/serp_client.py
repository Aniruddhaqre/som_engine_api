import base64
import os
from typing import Dict, List

import httpx


class DataForSEOEngine:
    def __init__(self):
        # DFS uses Basic Auth via Login and Password
        self.login = os.getenv("DFS_LOGIN")
        self.password = os.getenv("DFS_PASSWORD")
        self.base_url = (
            "https://api.dataforseo.com/v3/serp/google/organic/live/advanced"
        )

        # Create the Base64 encoded auth string
        credentials = f"{self.login}:{self.password}"
        self.auth_header = {
            "Authorization": f"Basic {base64.b64encode(credentials.encode('utf-8')).decode('utf-8')}",
            "Content-Type": "application/json",
        }

    async def batch_check_queries(
        self, queries: List[str], target_url: str
    ) -> List[dict]:
        """
        Sends a single batched request to DataForSEO.
        Max 100 queries per request.
        """
        # 1. Construct the batch payload
        # Note: location_code 2840 is US. If you want India, use 2356.
        tasks_payload = [
            {
                "keyword": query,
                "location_code": 2840,
                "language_code": "en",
                "device": "desktop",
            }
            for query in queries
        ]

        async with httpx.AsyncClient(timeout=45.0) as client:
            try:
                response = await client.post(
                    self.base_url, headers=self.auth_header, json=tasks_payload
                )
                response.raise_for_status()
                data = response.json()
            except Exception as e:
                print(f"DataForSEO API Failure: {str(e)}")
                # Return empty defaults if the whole batch fails
                return [
                    {
                        "query": q,
                        "aio_triggered": False,
                        "client_cited": False,
                        "cvm_score": 0,
                        "top_3_competitor_urls": [],
                    }
                    for q in queries
                ]

        # 2. Parse the complex nested response from DFS
        parsed_results = []

        for task in data.get("tasks", []):
            if "result" not in task or not task["result"]:
                continue

            keyword = task["data"]["keyword"]
            items = task["result"][0].get("items", [])

            # Look for the AI Overview element in the SERP items
            # Note: DFS typically tags this as type: "ai_overview"
            aio_item = next(
                (item for item in items if item.get("type") == "ai_overview"), None
            )

            aio_triggered = bool(aio_item)
            client_cited = False
            competitors = []

            if aio_triggered:
                # Extract citation URLs (DFS stores them under 'references' or 'links' within the ai_overview item)
                # You may need to adjust this exact key based on DFS's latest JSON schema for AIO
                references = aio_item.get("references", [])
                cited_urls = [
                    ref.get("url", "") for ref in references if ref.get("url")
                ]

                # Check for client inclusion
                client_cited = any(target_url in url for url in cited_urls)

                # Get competitors if client is missing
                if not client_cited:
                    competitors = [url for url in cited_urls if target_url not in url][
                        :3
                    ]

            parsed_results.append(
                {
                    "query": keyword,
                    "aio_triggered": aio_triggered,
                    "client_cited": client_cited,
                    "cvm_score": 10 if client_cited else 0,
                    "top_3_competitor_urls": competitors,
                }
            )

        return parsed_results
