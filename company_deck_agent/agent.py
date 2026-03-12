import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent

from company_research_agent.agent import build_company_intelligence
from tools.build_sales_playbook import build_sales_playbook_from_json
from ppt_builder_agent.agent import build_presentation_from_json

env_path = Path(__file__).resolve().parent.parent / "company_research_agent" / ".env"
load_dotenv(env_path)

MODEL = os.getenv("MODEL", "gemini-2.5-flash")


def run_full_company_deck(company_url: str) -> dict:
    """
    Build the full Digy4 company deck pipeline:
    1. Company intelligence
    2. Sales playbook
    3. PowerPoint deck
    """
    print("STEP 1: build_company_intelligence")
    company_intelligence_json = build_company_intelligence(company_url)

    print("STEP 2: build_sales_playbook_from_json")
    sales_playbook_json = build_sales_playbook_from_json(company_intelligence_json)

    print("STEP 3: build_presentation_from_json")
    presentation_result = build_presentation_from_json(
        company_intelligence_json,
        sales_playbook_json,
    )

    return {
        "company_intelligence_json": company_intelligence_json,
        "sales_playbook_json": sales_playbook_json,
        "presentation_result": presentation_result,
    }


root_agent = Agent(
    name="company_deck_agent",
    model=MODEL,
    description="Builds a full Digy4 company deck from a company URL.",
    instruction=(
        "When the user provides a company URL, call the run_full_company_deck tool. "
        "Return the final result clearly."
    ),
    tools=[run_full_company_deck],
)