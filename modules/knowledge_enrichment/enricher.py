import requests
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from dotenv import load_dotenv
import os

from .schema import EnrichedProjectSchema
from database.models import Project, Skill, TargetRole, SessionLocal

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.1-flash-lite",
    google_api_key=os.getenv("GEMINI_API_KEY")
)


# ─── GitHub README Fetcher ───────────────────────────────────────────────────

def fetch_github_readme(github_url: str) -> str:
    # Convert github.com URL to raw README API call
    # e.g. https://github.com/user/repo → https://api.github.com/repos/user/repo/readme
    parts = github_url.rstrip("/").split("/")
    user, repo = parts[-2], parts[-1]

    api_url = f"https://api.github.com/repos/{user}/{repo}/readme"
    headers = {"Accept": "application/vnd.github.v3.raw"}

    response = requests.get(api_url, headers=headers)
    if response.status_code == 200:
        return response.text
    else:
        raise ValueError(f"Could not fetch README for {github_url}. Status: {response.status_code}")


# ─── LLM Enrichment ──────────────────────────────────────────────────────────

def enrich_project(raw_input: str, github_url: str = None, demo_url: str = None) -> EnrichedProjectSchema:
    structured_llm = llm.with_structured_output(EnrichedProjectSchema)

    prompt = PromptTemplate.from_template("""
    You are an expert software engineer analyzing a project.

    Extract and infer the following from the project description below:
    - name: project name
    - description: clean 2-3 line summary
    - tech_stack: list of technologies explicitly mentioned
    - domains: infer from context (e.g. ML, NLP, Backend, DevOps, Frontend)
    - skills_used: granular skills inferred from tech and description
    - complexity_level: beginner, intermediate, or advanced

    If information is missing return null rather than inventing values.

    Project Input:
    {raw_input}
    """)

    chain = prompt | structured_llm
    result = chain.invoke({"raw_input": raw_input})

    # Attach URLs if provided
    result.github_url = github_url
    result.demo_url = demo_url

    return result


# ─── CLI Input ────────────────────────────────────────────────────────────────

def collect_additional_projects(candidate_id: int):
    print("\n─── Additional Projects (optional) ───")
    add = input("Do you want to add projects not on your resume? (y/n): ")
    if add.lower() != "y":
        print("Skipping additional projects.")
        return

    while True:
        print("\nHow would you like to add this project?")
        print("1. Write description manually")
        print("2. Provide GitHub link")
        choice = input("Choice (1/2): ").strip()

        github_url = None
        demo_url = None
        raw_input = ""

        if choice == "1":
            print("Paste your project description and tech stack (press Enter twice when done):")
            lines = []
            while True:
                line = input()
                if line == "":
                    break
                lines.append(line)
            raw_input = "\n".join(lines)

        elif choice == "2":
            github_url = input("GitHub URL: ").strip()
            print("Fetching README...")
            try:
                raw_input = fetch_github_readme(github_url)
                print("README fetched successfully.")
            except ValueError as e:
                print(f"Error: {e}")
                continue
            demo_url = input("Demo URL (optional, press Enter to skip): ").strip() or None

        else:
            print("Invalid choice.")
            continue

        print("\nEnriching project via LLM...")
        enriched = enrich_project(raw_input, github_url, demo_url)

        print("\nEnriched project:")
        print(enriched.model_dump_json(indent=2))

        confirm = input("\nSave this project? (y/n): ")
        if confirm.lower() == "y":
            save_project(candidate_id, enriched)
            print("Project saved.")

        another = input("\nAdd another project? (y/n): ")
        if another.lower() != "y":
            break


# ─── Target Roles ─────────────────────────────────────────────────────────────

def collect_target_roles(candidate_id: int):
    print("\n─── Target Roles ───")
    print("Enter your target internship roles (1st preference is mandatory):\n")

    roles = []

    # 1st preference — mandatory
    role1 = input("1st preference (mandatory): ").strip()
    if not role1:
        print("1st preference cannot be empty.")
        return
    roles.append((role1, 1))

    # 2nd preference — optional
    role2 = input("2nd preference (optional, press Enter to skip): ").strip()
    if role2:
        roles.append((role2, 2))

    # 3rd preference — optional
    role3 = input("3rd preference (optional, press Enter to skip): ").strip()
    if role3:
        roles.append((role3, 3))

    save_target_roles(candidate_id, roles)
    print(f"\nSaved {len(roles)} target role(s).")


# ─── DB Saves ────────────────────────────────────────────────────────────────

def save_project(candidate_id: int, project: EnrichedProjectSchema):
    session = SessionLocal()
    try:
        p = Project(
            candidate_id=candidate_id,
            name=project.name,
            description=project.description,
            tech_stack=project.tech_stack,
            domains=project.domains,
            skills_used=project.skills_used,
            complexity_level=project.complexity_level,
            github_url=project.github_url,
            demo_url=project.demo_url,
            source="manual"
        )
        session.add(p)
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


def save_target_roles(candidate_id: int, roles: list[tuple]):
    session = SessionLocal()
    try:
        for role_name, priority in roles:
            role = TargetRole(
                candidate_id=candidate_id,
                role_name=role_name,
                priority=priority
            )
            session.add(role)
        session.commit()
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


# ─── Main Entry ──────────────────────────────────────────────────────────────

def run_knowledge_enrichment(candidate_id: int):
    collect_additional_projects(candidate_id)
    collect_target_roles(candidate_id)
    print("\nKnowledge enrichment complete.")