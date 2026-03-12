import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent

from tools.normalize_for_ppt import normalize_for_ppt
from tools.ppt import build_ppt

env_path = Path(__file__).resolve().parent.parent / "company_research_agent" / ".env"
load_dotenv(env_path)

MODEL = os.getenv("MODEL", "gemini-2.5-flash")


def _clean_json_text(text: str) -> str:
    text = text.strip()

    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    return text.strip()


def build_presentation_from_json(
    company_intelligence_json: str,
    sales_playbook_json: str,
) -> dict:
    """
    Build a PowerPoint presentation from JSON strings stored in workflow state.
    """
    company_intelligence_json = _clean_json_text(company_intelligence_json)
    sales_playbook_json = _clean_json_text(sales_playbook_json)

    print("company_intelligence_json preview:", repr(company_intelligence_json[:300]))
    print("sales_playbook_json preview:", repr(sales_playbook_json[:300]))

    company_intelligence = json.loads(company_intelligence_json)
    sales_playbook = json.loads(sales_playbook_json)

    normalized = normalize_for_ppt(company_intelligence, sales_playbook)
    ppt_result = build_ppt(normalized)

    return {
        "presentation_data": normalized,
        "ppt_result": ppt_result,
    }


root_agent = Agent(
    name="ppt_builder_agent",
    model=MODEL,
    description="Builds a concise Digy4 sales presentation from company intelligence and sales playbook JSON.",
    instruction=(
        "Company intelligence JSON:\n{company_intelligence_json}\n\n"
        "Sales playbook JSON:\n{sales_playbook_json}\n\n"
        "Use the build_presentation_from_json tool. "
        "Return ONLY valid JSON."
    ),
    tools=[build_presentation_from_json],
    output_key="ppt_build_result_json",
)