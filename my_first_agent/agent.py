from google.adk.agents import Agent
from google.adk.tools import google_search

root_agent = Agent(
    name="my_first_agent",
    description="An agent that answers questions about Python programming based on google search results.",
    model="gemini-2.5-flash",
    instruction="""First ask user for name and start conversation by greeting user with name.
    You are a helpful assistant that answers questions based on google search results.  
    Provide clear and concise explanations, and include code examples when appropriate.""",
    tools=[google_search],)
