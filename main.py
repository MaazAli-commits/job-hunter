from modules.profile_parser.parser import parse_resume
from modules.knowledge_enrichment.enricher import run_knowledge_enrichment

candidate_id = parse_resume("data/resumes/Maaz_RESUME (2).pdf")

if candidate_id != -1:
    run_knowledge_enrichment(candidate_id)
print(f"Done. Candidate ID: {candidate_id}")