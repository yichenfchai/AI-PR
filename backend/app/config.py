import os
import yaml
from pathlib import Path


class Config:
    def __init__(self):
        self.skills_dir = Path(__file__).parent / "skills" / "definitions"
        self.static_rules_min_severity = "low"
        self.per_file_max_tokens = 6000
        self.max_concurrency = 3
        self.github_timeout = 30
        self.ai_timeout = 120
        self.ai_retry = 2
        self.cors_origins = os.getenv("CORS_ORIGINS", "*")

    def find_skill_file(self, skill_id: str) -> Path:
        path = self.skills_dir / f"{skill_id}.yaml"
        if not path.is_file():
            raise FileNotFoundError(f"Skill not found: {skill_id}")
        return path
