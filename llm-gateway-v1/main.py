from fastapi import FastAPI, HTTPException, status
from database import init_db, create_user, get_user, deduct_tokens, log_request
from schemas import UserCreate, UserResponse, TicketExtraction, ExtractRequest, ChatStreamerRequest
import sqlite3
from contextlib import asynccontextmanager
from llm_client import extract_ticket, stream_chat, tool_call
import time
from fastapi.responses import StreamingResponse 


# A **lifespan** **handler** lets you define code that runs 
# **right before the server starts accepting requests**, and right after it shuts down:

@asynccontextmanager
async def lifespan(app: FastAPI):
    
    init_db()
    yield # The application runs while waiting here
    
    print("Application shutting down...")

app = FastAPI(lifespan=lifespan)

@app.get("/")
def health_check():
    return {"status": "running", "docs": "/docs"}

@app.post("/users", response_model = UserResponse, status_code = status.HTTP_201_CREATED) # this ensures that newly created row matches the resource
def add_user(user: UserCreate):
    try:
        create_user(user.username, user.token_limit)
        return get_user(user.username)
    except sqlite3.IntegrityError:
        raise HTTPException(status_code= 409, detail = "Username already exists")
    # should this return something, or just execute the query?
    # yes a status code to signal that change was committed successfully

@app.get("/users/{username}", response_model = UserResponse) # usingh response model ensures that only what is necessary is returned
# to the client to safely guard sensitive columns of the db
def find_user(username:str):
    row = get_user(username) # string should be passed directly or python considers it a "set"
    
    if not row:
        raise HTTPException(status_code= 404, detail = "Username not found!")
    
    return row

@app.post("/extract", response_model=TicketExtraction) # response_model tells the 
#swagger UI to display the response in what exact schema.
def extract_request(payload: ExtractRequest):
    start_time = time.perf_counter()

    

    user = get_user(payload.username)

    if not user: # if not user not checked first the error will be 500 internal error instead of
        # 404 not found error, so first check if the user exists
        latency_ms = (time.perf_counter() - start_time) * 1000
        log_request(payload.username, latency_ms,tokens_used=0,status_code=404)
        raise HTTPException(status_code = 404, detail = "Username not found")
    
    if user["token_limit"] <=0:
        latency_ms = (time.perf_counter() - start_time) * 1000
        log_request(payload.username, latency_ms,tokens_used=0,status_code=429)
        raise HTTPException(status_code=429, detail ="Token quota exceeded / Too many requests")
    
    try:
        parsed_ticket, token_used = extract_ticket(payload.raw_text)
    except Exception as e:
        latency_ms = (time.perf_counter() - start_time) * 1000
        log_request(payload.username, latency_ms,tokens_used=0,status_code=502)
        raise HTTPException(status_code=502, detail = f"LLM upstream error: {e}") # why use f-string
    # instead of normal string here

    deduct_tokens(payload.username, token_used)
    latency_ms = (time.perf_counter() - start_time) * 1000
    log_request(payload.username, latency_ms, tokens_used=token_used, status_code=200)
    return parsed_ticket

@app.post("/chat/stream")
def chat_stream(payload: ChatStreamerRequest):
    # 1. Pre-flight checks BEFORE returning StreamingResponse (so 404/429 headers can still be sent)
    user = get_user(payload.username)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user["token_limit"] <= 0:
        log_request(
            username=payload.username,
            status_code=429,
            tokens_used=0,
            latency_ms=0.0,
        )
        raise HTTPException(status_code=429, detail="Token quota exceeded")

    # 2. SSE generator wrapping stream_chat + post-stream accounting
    def event_generator():
        t0 = time.perf_counter()
        tokens_used = 0
        try:
            for text_chunk, final_tokens in stream_chat(payload.prompt):
                if text_chunk is not None:
                    # Escape newlines so multi-line chunks stay valid single-event SSE frames
                    safe_chunk = text_chunk.replace("\n", "\\n")
                    yield f"data: {safe_chunk}\n\n"
                if final_tokens is not None:
                    tokens_used = final_tokens

            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            deduct_tokens(payload.username, tokens_used)
            log_request(
                username=payload.username,
                status_code=200,
                tokens_used=tokens_used,
                latency_ms=latency_ms,
            )
            yield "data: [DONE]\n\n"

        except Exception as e:
            latency_ms = round((time.perf_counter() - t0) * 1000, 1)
            log_request(
                username=payload.username,
                status_code=502,
                tokens_used=0,
                latency_ms=latency_ms,
            )
            yield f"data: [ERROR] {e}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/chat/tools")
def ToolChatRequest(req: ChatStreamerRequest): # we always pass the params as pydantic model, as they are treated as URL?? 
    # this is new I need to remember this
    row = get_user(req.username)
    if not row:
        raise HTTPException(status_code=404, detail="User not found")
    token_limit = row["token_limit"]

    if token_limit <= 0:
        raise HTTPException(status_code=429, detail="Quota Exceeded")

    t0 = time.perf_counter()
    try:
        reply, token_used = tool_call(req.username, req.prompt)

        latency_ms = round((time.perf_counter() - t0)*1000, 1)
        deduct_tokens(req.username, token_used)
        log_request(req.username,latency_ms=latency_ms,tokens_used=token_used,status_code=200)

    except Exception as e:
        latency_ms = round((time.perf_counter() - t0)*1000, 1)
        log_request(
            username = req.username,
            status_code=502,
            tokens_used=0,
            latency_ms=latency_ms  # does the orientation of passing arguments matter?
        )
        raise HTTPException(status_code=502, detail= str(e))

    return {"reply" : reply, "tokens_used" : token_used}

    

    
