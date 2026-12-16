from app.engines.base import EngineBase


class EvolutionEngine(EngineBase):
    code = "EVOLUTION"
    name = "Evolution Improvement Engine"

    def summarize_metrics(self, event_count: int, case_count: int, task_count: int) -> dict:
        return {
            "events_total": event_count,
            "cases_total": case_count,
            "tasks_total": task_count,
            "measurement_note": "Counts are operational indicators, not a quality score.",
        }

    def validate_proposal(self, title: str, rationale: str) -> dict:
        return {
            "title": title,
            "rationale": rationale,
            "status": "proposed",
            "requires_human_review": True,
        }
