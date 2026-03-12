import json
import os
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent

from tools.scrape import scrape_company_site
from tools.extract import extract_company_profile
from tools.extract_tech import extract_tech_profile
from tools.fingerprint import fingerprint_website_stack
from tools.extract_hiring_stack import extract_hiring_stack

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path)

MODEL = os.getenv("MODEL", "gemini-2.5-flash")


def build_company_intelligence(company_url: str) -> str:
    """
    Build a structured company intelligence profile from a company URL.
    """
    scraped_data = scrape_company_site(company_url)
    company_profile = extract_company_profile(scraped_data)
    tech_profile = extract_tech_profile(scraped_data)
    fingerprint_profile = fingerprint_website_stack(company_url)
    hiring_profile = extract_hiring_stack(scraped_data)

    final_result = {
        "input": {
            "company_url": company_url,
        },
        "source_data": {
            "normalized_url": scraped_data.get("normalized_url", ""),
            "domain": scraped_data.get("domain", ""),
            "discovered_urls": scraped_data.get("discovered_urls", []),
            "analyzed_urls": fingerprint_profile.get("analyzed_urls", []),
        },
        "quick_facts": company_profile.get("quick_facts", {}),
        "business_overview": company_profile.get("business_overview", {}),
        "recent_developments": company_profile.get("recent_developments", {}),
        "tech_platform_focus": {
            "business_model": company_profile.get("tech_platform_focus", {}).get("business_model", ""),
            "cloud_stack": company_profile.get("tech_platform_focus", {}).get("cloud_stack", ""),
            "integrations": company_profile.get("tech_platform_focus", {}).get("integrations", []),
            "api_standards": tech_profile.get("api_standards", []),
            "tech_summary": tech_profile.get("summary", ""),
            "tech_signals": {
                "content_based": tech_profile,
                "website_fingerprint": fingerprint_profile,
                "hiring_signals": hiring_profile,
            },
        },
        "market_position": company_profile.get("market_position", {}),
    }

    return json.dumps(final_result)


root_agent = Agent(
    name="company_research_agent",
    model=MODEL,
    description="Researches a company from its website URL and returns structured company intelligence JSON.",
    instruction=(
        "When the user provides a company URL, call the build_company_intelligence tool. "
        "Return ONLY the JSON result. Do not add explanations or text."
    ),
    tools=[build_company_intelligence],
    output_key="company_intelligence_json",
)