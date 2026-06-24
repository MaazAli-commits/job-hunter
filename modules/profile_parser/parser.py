import pdfplumber
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv
import os

from .schema import CandidateSchema
from database.models import Candidate, Project, Skill, SessionLocal, init_db

load_dotenv()

# Create LLM once at module level
llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    google_api_key=os.getenv("GEMINI_API_KEY")
)


def extract_text_from_pdf(pdf_path: str) -> str:
    text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            text += page.extract_text() or ""
    return text


def extract_structured_data(raw_text: str) -> CandidateSchema:
    structured_llm = llm.with_structured_output(CandidateSchema)

    prompt = PromptTemplate.from_template("""
    You are an expert resume parser.
    
    Extract all information from this resume and return it as structured data.
    
    Instructions:
    - If information is missing return null rather than inventing values
    - Only extract information explicitly present in the resume, except for:
        - domains: infer from project context (e.g. ML, NLP, Backend, DevOps)
        - skills_used: infer from project description and tech stack
        - complexity_level: infer as beginner, intermediate, or advanced
    - Extract every skill mentioned, categorize each as ML, Backend, DevOps, Frontend, Database, or Other
    - If github_url or demo_url are present extract them, otherwise return null
    
    Resume:
    {resume_text}
    """)

    chain = prompt | structured_llm
    return chain.invoke({"resume_text": raw_text})


def save_to_db(candidate_data: CandidateSchema) -> int:
    init_db()
    session = SessionLocal()

    try:
        existing = (
        session.query(Candidate)
        .filter_by(email=candidate_data.email)
        .first()
        )

        if existing:
            print(f"Candidate already exists with id: {existing.id}")
            return existing.id
        
        candidate = Candidate(
            name=candidate_data.name,
            email=candidate_data.email,
            phone=candidate_data.phone,
            education=[e.model_dump() for e in candidate_data.education]
        )
        session.add(candidate)
        session.flush()

        for p in candidate_data.projects:
            project = Project(
                candidate_id=candidate.id,
                name=p.name,
                description=p.description,
                tech_stack=p.tech_stack,
                domains=p.domains,
                skills_used=p.skills_used,
                complexity_level=p.complexity_level,
                github_url=p.github_url,
                demo_url=p.demo_url,
                source="resume"
            )
            session.add(project)

        for s in candidate_data.skills:
            skill = Skill(
                candidate_id=candidate.id,
                name=s.name,
                category=s.category
            )
            session.add(skill)

        session.commit()
        print(f"Candidate saved with id: {candidate.id}")
        return candidate.id

    except Exception as e:
        session.rollback()
        raise e

    finally:
        session.close()


def parse_resume(pdf_path: str) -> int:
    print("Extracting text from PDF...")
    raw_text = extract_text_from_pdf(pdf_path)

    print("Extracting structured data via LLM...")
    candidate_data = extract_structured_data(raw_text)

    # Inspect before saving — catches bad extraction early
    print("\nExtracted data:")
    print(candidate_data.model_dump_json(indent=2))

    confirm = input("\nLooks good? Save to database? (y/n): ")
    if confirm.lower() != "y":
        print("Aborted.")
        return -1

    print("Saving to database...")
    return save_to_db(candidate_data)