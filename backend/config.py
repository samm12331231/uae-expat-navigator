import os
from dotenv import load_dotenv

load_dotenv()

# Paths
CHROMA_PATH = os.getenv("CHROMA_PATH", "./data/chroma_db")
SOURCE_DIR = os.getenv("SOURCE_DIR", "./data/pdfs")

# Models
EMBEDDING_MODEL = "text-embedding-3-small"
LLM_MODEL = "llama-3.3-70b-versatile"

# Mapping for ingestion
AUTHORITY_MAP = {
    "RTA": "Roads and Transport Authority",
    "ICP": "Federal Authority for Identity, Citizenship, Customs & Port Security",
    "MOHRE": "Ministry of Human Resources and Emiratisation",
    "GDRFA": "General Directorate of Residency and Foreigners Affairs",
}

# Countries that get the South-Asian alternative path
SOUTH_ASIAN_COUNTRIES = [
    "India", "Pakistan", "Philippines", "Bangladesh", "Sri Lanka", "Nepal"
]

def source_authority(filename):
    # The archived filenames for renewals and status changes have swapped prefixes.
    if filename.startswith("GDRFA_renewal_residency"):
        return AUTHORITY_MAP["ICP"]
    if filename == "ICP_visa_status_change.pdf":
        return AUTHORITY_MAP["GDRFA"]
    return AUTHORITY_MAP.get(filename.split("_")[0], "Unknown")
