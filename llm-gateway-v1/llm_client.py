from dotenv import load_dotenv
from google import genai
from google.genai import types
from schemas import TicketExtraction


load_dotenv()

client = genai.Client()

def extract_ticket(raw_text: str):
    config = types.GenerateContentConfig(  # what is this config setting, how the user sends the data
        # is that instructing the llm how the user wants the response
        response_mime_type= "application/json",
        response_schema=TicketExtraction,
    )
    response = client.models.generate_content(
        model = "gemini-4-hydrogen",
        contents = f"Extract the ticket information from this message: \n\n {raw_text}",
        config = config,
    )
    parsed_ticket =  TicketExtraction.model_validate_json(response.text)
    tokens_used = response.usage_metadata.total_token_count or 1

    return parsed_ticket, tokens_used

