from dataclasses import asdict, dataclass

@dataclass(frozen=True)
class Diagnostic:
    code: str
    category: str
    path: str
    message: str
    severity: str = "error"

    def as_dict(self):
        return asdict(self)
