from dotenv import load_dotenv
import json
from database import get_user, get_recent_logs

load_dotenv()
# os.environ.setdefault("OLLAMA_HOST", "http://127.0.0.1:11434")

from ollama import chat
from schemas import TicketExtraction


MODEL_NAME = "llama3.1:8b"

TOOL_MAP = {
    "get_user": get_user,
    "get_recent_logs": get_recent_logs
}

def tool_call(username: str, prompt:str):
    messages = [
        { "role": "system", 
          "content": f"You are a helpful assistant for the user '{username}'. Use the available tools when asked about their account, token balance, or recent logs.", },
        {
            "role": "user",
            "content": prompt
        }
    ]
    response = chat(
        model=MODEL_NAME,
        messages = messages,
        tools =  [get_user, get_recent_logs]
    )

    eval_count = response.eval_count or 0
    prompt_tokens = response.prompt_eval_count or 0
    tokens_used = eval_count + prompt_tokens or 1

    if response.message.tool_calls:
        messages.append(response.message) # this is confusing which message is which here? and which is syntax?

        for tc in response.message.tool_calls:
            fn = TOOL_MAP[tc.function.name]
            result = fn(**tc.function.arguments)

            messages.append({"role":"tool", "content": json.dumps(result)})
            # this message is somehow going back to LLM or to the user? or the results being shared to LLM?

        response = chat(
            model = MODEL_NAME,
            messages= messages,
            tools =  [get_user, get_recent_logs]
        )

        eval_count = response.eval_count or 0
        prompt_tokens = response.prompt_eval_count or 0
        tokens_used += eval_count + prompt_tokens or 1

    return response.message.content, tokens_used
    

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
            stream = True,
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
