from app.engines.base import EngineBase


class IntelligenceEngine(EngineBase):
    code = "INTELLIGENCE"
    name = "Intelligence Analysis Engine"

    def analyze_event(self, event) -> dict:
        description = (event.description or "").lower()
        indicators = []
        if any(word in description for word in ("error", "failed", "failure", "خطأ", "فشل")):
            indicators.append("possible_operational_issue")
        if not indicators:
            indicators.append("general_information")

        return {
            "event_id": event.id,
            "indicators": indicators,
            "confidence": 0.55 if indicators[0] == "possible_operational_issue" else 0.35,
            "recommendation": (
                "Review the source and verify the issue before taking action."
                if indicators[0] == "possible_operational_issue"
                else "Record and monitor this information."
            ),
            "method": "transparent_rule_based_v1",
            "limitations": "This is a basic heuristic, not a verified diagnosis or autonomous decision.",
        }
