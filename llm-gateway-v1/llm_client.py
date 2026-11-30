from dotenv import load_dotenv
from google import genai
from google.genai import types
from schemas import TicketExtraction


load_dotenv()

client = genai.Client()

def extract_ticket(raw_text: str) -> TicketExtraction:
    config = types.GenerateContentConfig(
        response_mime_type= "application/json",
        response_schema=TicketExtraction,
    )
    response = client.models.generate_content(
        model = "gemini-4-hydrogen",
        contents = f"Extract the ticket information from this message: \n\n {raw_text}",
        config = config,
    )
    return TicketExtraction.model_validate_json(response.text)

