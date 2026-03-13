import logging
import requests
from app.config import settings

logger = logging.getLogger(__name__)


def tailor_resume(resume_text: str, job_description: str) -> str:
    """
    Use local Ollama LLM to reorder/highlight resume content for a specific JD.
    NEVER fabricates — only rearranges and emphasizes existing content.
    Falls back to original resume if Ollama is unavailable.
    """
    prompt = f"""You are an expert resume editor. Your ONLY job is to reorder and highlight
existing resume content to better match the job description below.

STRICT RULES:
- NEVER add skills, experience, projects, or certifications the candidate doesn't have
- NEVER fabricate or invent anything
- Only reorder sections so the most relevant content appears first
- Emphasize existing keywords that match the job description
- Keep all factual content intact
- Output clean, professional resume text

--- ORIGINAL RESUME ---
{resume_text}

--- JOB DESCRIPTION ---
{job_description}

--- TAILORED RESUME (reordered, same facts) ---"""

    try:
        response = requests.post(
            f"{settings.OLLAMA_BASE_URL}/api/generate",
            json={
                "model": settings.OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0.3,
                    "top_p": 0.8,
                },
            },
            timeout=120,
        )

        if response.status_code == 200:
            tailored = response.json().get("response", "").strip()
            if tailored:
                logger.info("Resume tailored successfully via Ollama.")
                return tailored

        logger.warning(f"Ollama returned status {response.status_code}. Using original resume.")
        return resume_text

    except requests.ConnectionError:
        logger.warning("Ollama not running. Using original resume. Start Ollama with: ollama serve")
        return resume_text
    except Exception as e:
        logger.error(f"Resume tailoring failed: {e}. Using original resume.")
        return resume_text


def check_ollama_status() -> dict:
    """Check if Ollama is running and which models are available."""
    try:
        resp = requests.get(f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=5)
        if resp.status_code == 200:
            models = [m["name"] for m in resp.json().get("models", [])]
            return {"status": "running", "models": models}
        return {"status": "error", "models": []}
    except requests.ConnectionError:
        return {"status": "not_running", "models": []}
