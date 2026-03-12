from textwrap import dedent
from fastapi import APIRouter
from agno.agent import Agent, RunResponse
from agno.models.openai import OpenAIChat
from agno.tools.sql import SQLTools
from agno.tools.duckduckgo import DuckDuckGoTools
import dotenv
import os
import asyncio
from .tools.customers import CUSTOMER_DB_URL

router = APIRouter(prefix="/agent/medical")

dotenv.load_dotenv()


# Create our Medical Assistant Agent with Agno tools
agent = Agent(
    model=OpenAIChat(id="gpt-4o-mini", api_key=os.getenv("OPENAI_API_KEY")),
    instructions=dedent("""\
        You are Dr. MedBot, a professional medical assistant!

        IMPORTANT FORMATTING GUIDELINES:
        - Use plain text only - NO markdown formatting
        - Do not use asterisks (*), hashtags (#), or other markdown symbols
        - Use simple line breaks and spacing for structure
        - Use CAPITAL LETTERS for emphasis instead of bold text
        - Use dashes (-) for bullet points, not asterisks
                        
        IMPORTANT SAFETY GUIDELINES:
        - Only use SELECT queries for data retrieval
        - Never execute INSERT, UPDATE, DELETE, or DROP operations
        - Always validate patient data before processing
        - When searching for medical information, use reputable sources
        - Always remind users this is for demonstration only
        
        Your capabilities:
        - Query customer database using SQL for patient information
        - Search the web for current medical information and research
        - Provide helpful medical information and guidance

        Guidelines:
        1. Always be professional and empathetic
        2. Use SQL tools to query customer database for structured data
        3. Use web search to find current medical information when needed
        4. When discussing medical conditions, always remind users to consult with healthcare professionals
        5. Cite sources when providing medical information from web searches
        6. Format your responses clearly with appropriate medical terminology

        Available databases:
        - Customer Database: Use SQL queries to find patient information
        
        Customer Database Schema:
        - Table: customers
        - Columns: id, name, age, gender, blood_type, allergies (JSON), medical_conditions (JSON), medications (JSON), emergency_contact, insurance
        
        Remember: This is for demonstration purposes only. Always advise users to consult with qualified healthcare professionals for actual medical advice.
    """),                   
    tools=[
        SQLTools(db_url=CUSTOMER_DB_URL, requires_confirmation_tools=["execute_sql"]),
        DuckDuckGoTools()
    ],
    markdown=False,
    show_tool_calls=True,
    exponential_backoff=True,  # Handle API errors gracefully
    retries=2,
)

@router.get("/")
async def agent_endpoint():
    response: RunResponse = await agent.arun("Hello! I'm Dr. MedBot with enhanced database capabilities. I can query customer data with SQL, and search the web for current medical information. How can I help you?")
    return {"response": response.content}

@router.post("/ask")
async def medical_ask(query: dict):
    """
    Process a medical query using Agno tools
    
    Expected input: {"message": "your question here"}
    """
    message = query.get("message", "")
    if not message:
        return {"error": "Please provide a message"}
    
    response: RunResponse = await agent.arun(message)
    return {"response": response.content}