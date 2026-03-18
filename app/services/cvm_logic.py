# app/services/cvm_logic.py
from app.schemas.som import GSCQuery, ScoredQuery
from typing import List

class CVMEngine:
    def __init__(self):
        # Your proprietary weights (The Black Box)
        self.click_weight = 1.5
        self.impression_weight = 0.2
        self.position_penalty = 0.8
        
        # High-intent modifiers
        self.intent_multipliers = {
            "buy": 2.0, "best": 1.5, "vs": 1.8, 
            "compare": 1.8, "review": 1.3, "how to": 1.2
        }

    def _calculate_base_score(self, item: GSCQuery) -> float:
        safe_position = max(item.position, 1.0)
        base = (item.clicks * self.click_weight) + (item.impressions * self.impression_weight)
        return base / (safe_position ** self.position_penalty)

    def _apply_intent_modifier(self, query: str, base_score: float) -> float:
        multiplier = 1.0
        query_lower = query.lower()
        for word, mod in self.intent_multipliers.items():
            if word in query_lower:
                multiplier = max(multiplier, mod)
        return base_score * multiplier

    def score_queries(self, queries: List[GSCQuery]) -> List[ScoredQuery]:
        scored_results = []
        
        for q in queries:
            base_score = self._calculate_base_score(q)
            final_score = self._apply_intent_modifier(q.query, base_score)
            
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
                    clicks=q.clicks,           # <-- ADDED to match new schema
                    impressions=q.impressions  # <-- ADDED to match new schema
                )
            )
            
        return sorted(scored_results, key=lambda x: x.cvm_score, reverse=True)