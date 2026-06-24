from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Text, JSON, DateTime
from datetime import datetime


class Base(DeclarativeBase):
    pass


class Candidate(Base):
    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True)
    phone = Column(String)
    education = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    projects = relationship(
        "Project",
        back_populates="candidate",
        cascade="all, delete-orphan"
    )
    skills = relationship(
        "Skill",
        back_populates="candidate",
        cascade="all, delete-orphan"
    )
    target_roles = relationship(
    "TargetRole",
    back_populates="candidate",
    cascade="all, delete-orphan"
    )


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id", ondelete="CASCADE"))
    name = Column(String, nullable=False)
    description = Column(Text)
    tech_stack = Column(JSON)
    domains = Column(JSON)
    skills_used = Column(JSON)
    complexity_level = Column(String)
    github_url = Column(String)
    demo_url = Column(String)
    source = Column(String)  # resume, manual, github
    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="projects")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id"))
    name = Column(String, nullable=False)
    category = Column(String)  # ML, Backend, DevOps etc
    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="skills")
    
class TargetRole(Base):
    __tablename__ = "target_roles"

    id = Column(Integer, primary_key=True)
    candidate_id = Column(Integer, ForeignKey("candidates.id", ondelete="CASCADE"))
    role_name = Column(String, nullable=False)
    priority = Column(Integer, nullable=False)  # 1 = primary, 2 = secondary etc
    created_at = Column(DateTime, default=datetime.utcnow)

    candidate = relationship("Candidate", back_populates="target_roles")


engine = create_engine("sqlite:///data/internship_hunter.db", echo=False)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
)


def init_db():
    Base.metadata.create_all(engine)