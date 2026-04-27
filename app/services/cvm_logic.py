# app/services/cvm_logic.py
from app.schemas.som import GSCQuery, ScoredQuery
from app.core.utils import extract_brand_from_url
from typing import List, Optional

class CVMEngine:
    def __init__(self):
        # Proprietary Weights (The "Black Box" constants)
        self.click_weight = 1.5
        self.impression_weight = 0.2
        self.position_penalty = 0.8
        
        # Semantic Intent Modifiers
        self.intent_multipliers = {
            "buy": 2.0,
            "best": 1.5,
            "vs": 1.8,
            "compare": 1.8,
            "review": 1.3,
            "how to": 1.2,
            "top": 1.4,
            "price": 1.5
        }

    def _calculate_base_score(self, item: GSCQuery) -> float:
        """Calculates the raw performance score based on GSC metrics."""
        safe_position = max(item.position, 1.0)
        base = (item.clicks * self.click_weight) + (item.impressions * self.impression_weight)
        return base / (safe_position ** self.position_penalty)

    def _apply_intent_modifier(self, query: str, base_score: float) -> float:
        """Boosts the score if the query contains high-intent commercial keywords."""
        multiplier = 1.0
        query_lower = query.lower()
        
        for word, mod in self.intent_multipliers.items():
            if word in query_lower:
                multiplier = max(multiplier, mod)
                
        return base_score * multiplier

    def score_queries(self, queries: List[GSCQuery], site_url: str, manual_brands: Optional[List[str]] = None) -> List[ScoredQuery]:
        """
        Processes raw GSC data:
        1. Filters out branded queries (auto-detected + manual).
        2. Scores the remaining high-intent queries.
        3. Tiers them by priority.
        """
        scored_results = []
        
        # Automated Brand Detection
        auto_brand = extract_brand_from_url(site_url)
        brand_filters = [auto_brand]
        
        if manual_brands:
            brand_filters.extend([b.lower() for b in manual_brands])

        for q in queries:
            query_lower = q.query.lower()
            
            # --- BRAND FILTERING ---
            # If the query contains the brand name, we skip it.
            if any(brand in query_lower for brand in brand_filters):
                continue
                
            # --- SCORING ---
            base_score = self._calculate_base_score(q)
            final_score = self._apply_intent_modifier(q.query, base_score)
            
            # --- TIERING LOGIC ---
            if final_score > 500:
                tier = "P1 - Critical"
            elif final_score > 100:
                tier = "P2 - High"
            elif final_score > 20:
                tier = "P3 - Medium"
            else:
                tier = "P4 - Low"
                
            scored_results.append(
                ScoredQuery(
                    query=q.query,
                    page_url=q.page_url,
                    cvm_score=round(final_score, 2),
                    priority_tier=tier,
                    clicks=q.clicks,
                    impressions=q.impressions
                )
            )
            
        # Return sorted by highest priority targets
        return sorted(scored_results, key=lambda x: x.cvm_score, reverse=True)