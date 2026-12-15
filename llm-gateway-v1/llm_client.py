from dotenv import load_dotenv
import os

load_dotenv(override=True)
os.environ.setdefault("OLLAMA_HOST", "http://127.0.0.1:11434")

from ollama import chat
from schemas import TicketExtraction


MODEL_NAME = "llama3.1:8b"


def extract_ticket(raw_text: str):
    response = chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": f"Extract the ticket information from this message:\n\n{raw_text}",
            }
        ],
        format=TicketExtraction.model_json_schema(),
        options={"temperature": 0},
    )

    parsed_ticket = TicketExtraction.model_validate_json(response.message.content)

    # Ollama returns prompt_eval_count and eval_count on the response object
    prompt_tokens = response.prompt_eval_count or 0
    completion_tokens = response.eval_count or 0
    tokens_used = (prompt_tokens + completion_tokens) or 1

    return parsed_ticket, tokens_used

def stream_chat(prompt: str):
    response = chat(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            stream = True
        )

    full_text = ""
    for chunk in response:
        content  = chunk.message.content
        if content:
            full_text+=content
            yield content, None

        if chunk.done:
            tokens_used = (chunk.eval_count or 0) + (chunk.prompt_eval_count or 0)
            if tokens_used <=0:
                tokens_used = max(1, len(full_text)//4)
            yield None, tokens_used
    