class EngineBase:
    code = "BASE"
    name = "Base Engine"

    def health(self) -> dict:
        return {"code": self.code, "name": self.name, "status": "available"}
