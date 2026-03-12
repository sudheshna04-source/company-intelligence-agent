import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent

from tools.build_sales_playbook import build_sales_playbook_from_json

env_path = Path(__file__).resolve().parent.parent / "company_research_agent" / ".env"
load_dotenv(env_path)

MODEL = os.getenv("MODEL", "gemini-2.5-flash")

root_agent = Agent(
    name="sales_playbook_agent",
    model=MODEL,
    description="Builds a Digy4 sales playbook from structured company intelligence JSON.",
    instruction=(
        "Use the company intelligence JSON below as the source of truth.\n\n"
        "Company intelligence:\n{company_intelligence_json}\n\n"
        "Call the build_sales_playbook_from_json tool with that JSON string. "
        "Return ONLY the JSON result. Do not add explanations or text."
    ),
    tools=[build_sales_playbook_from_json],
    output_key="sales_playbook_json",
)