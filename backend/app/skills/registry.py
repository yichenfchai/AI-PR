import yaml
from pathlib import Path
from typing import Optional


class SkillDefinition:
    def __init__(self, data: dict):
        self.id: str = data["id"]
        self.name: str = data["name"]
        self.description: str = data.get("description", "")
        self.icon: str = data.get("icon", "code")
        self.prompt_summary: str = data["prompt"]["summary"]
        self.prompt_file_analysis: str = data["prompt"]["file_analysis"]
        self.prompt_overall: str = data["prompt"]["overall"]
        self.supports_optimized_code: bool = data.get("supports_optimized_code", False)
        self.categories: list[str] = data.get("categories", [])
        self.output_schema: dict = data.get("output_schema", {})

    def to_frontend(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "icon": self.icon,
            "supportsOptimizedCode": self.supports_optimized_code,
            "categories": self.categories,
            "outputSchema": self.output_schema,
        }


class SkillRegistry:
    def __init__(self, skills_dir: Path):
        self.skills: dict[str, SkillDefinition] = {}
        self._load_all(skills_dir)

    def _load_all(self, skills_dir: Path):
        for yaml_file in skills_dir.glob("*.yaml"):
            with open(yaml_file, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            if data and "id" in data:
                skill = SkillDefinition(data)
                self.skills[skill.id] = skill

    def get(self, skill_id: str) -> Optional[SkillDefinition]:
        return self.skills.get(skill_id)

    def list_all(self) -> list[SkillDefinition]:
        return list(self.skills.values())
