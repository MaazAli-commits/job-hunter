from pydantic import BaseModel, Field
from typing import Optional


class EducationSchema(BaseModel):
    degree: str
    institution: str
    year: str
    cgpa: Optional[str] = None


class ProjectSchema(BaseModel):
    name: str = Field(description="Project name")
    description: str = Field(description="Project description")
    tech_stack: list[str]
    domains: list[str]          # LLM infers — ML, Backend, DevOps etc
    skills_used: list[str]      # LLM infers — more granular than tech_stack
    complexity_level: str       # beginner, intermediate, advanced
    github_url: Optional[str] = None
    demo_url: Optional[str] = None


class SkillSchema(BaseModel):
    name: str
    category: str               # ML, Backend, DevOps, etc


class CandidateSchema(BaseModel):
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    education: list[EducationSchema]
    projects: list[ProjectSchema]
    skills: list[SkillSchema]