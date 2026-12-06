from fastapi import FastAPI, HTTPException, status
from database import init_db, create_user, get_user, deduct_tokens
from schemas import UserCreate, UserResponse, TicketExtraction, ExtractRequest
import sqlite3
from contextlib import asynccontextmanager
from llm_client import extract_ticket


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
    user = get_user(payload.username)

    if not user: # if not user not checked first the error will be 500 internal error instead of
        # 404 not found error, so first check if the user exists
        raise HTTPException(status_code = 404, detail = "Username not found")
    
    if user["token_limit"] <=0:
            raise HTTPException(status_code=429, detail ="Token quota exceeded / Too many requests")
    
    try:
        parsed_ticket, token_used = extract_ticket(payload.raw_text)
    except Exception as e:
        raise HTTPException(status_code=502, detail = f"LLM upstream error: {e}") # why use f-string
    # instead of normal string here

    deduct_tokens(payload.username, token_used)

    return parsed_ticket
