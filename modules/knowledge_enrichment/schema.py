from pydantic import BaseModel
from typing import Optional, Literal


class EnrichedProjectSchema(BaseModel):
    name: str
    description: str
    tech_stack: list[str]
    domains: list[str]
    skills_used: list[str]
    complexity_level: Literal["beginner", "intermediate", "advanced"]
    github_url: Optional[str] = None
    demo_url: Optional[str] = None