from app.engines.base import EngineBase


class EagleEngine(EngineBase):
    code = "EAGLE"
    name = "Eagle Monitoring Engine"

    def normalize_event(self, payload: dict) -> dict:
        # Accepts only data explicitly submitted to ARTEX by an authorized source.
        return {
            "event_type": str(payload["event_type"]).strip(),
            "source": str(payload["source"]).strip(),
            "description": str(payload["description"]).strip(),
            "details": payload.get("details") or {},
        }
