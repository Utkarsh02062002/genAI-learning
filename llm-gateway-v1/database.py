
## IN database we don't raise any error that is handled in main, this is purely SQL and database handling file
from pydantic import BaseModel, Field
import sqlite3


def connect_help(db_path: str = "app_data.db") -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db(db_path: str = "app_data.db"):
    with connect_help(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users(
            username TEXT PRIMARY KEY,
            token_limit INTEGER NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS request_logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            latency_ms REAL,
            tokens_used INTEGER NOT NULL,
            status_code INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    conn.close()

def create_user(username: str, token_limit: int): ## params should be passed not as a class in this file. don't use class
    with connect_help() as conn:   
        conn.execute(
            "INSERT INTO users (username, token_limit) VALUES (?,?)", ## passing the params should be out of ""
            (username, token_limit)   
        )

def get_user(username:str):
    with connect_help() as conn:   
        row = conn.execute(
            "SELECT username, token_limit FROM users where username = ?",
            (username,) # if this is not a tuple python will treat it as string and pass it as individual letters
        ).fetchone()
        if row is None: return None
        return {"username": row["username"], "token_limit": row["token_limit"]}

def deduct_tokens(username: str, token_used: int):
    with connect_help() as conn: # what was connect_help, is this a endpoint?? "with" statement creates
        # connect_help() a context manager A Python object that automatically sets up a resource (like 
        # opening a database connection) and cleans it up (commits or closes it) when the indented block finishes.
        conn.execute(
            """
                UPDATE users
                SET token_limit = MAX(0, token_limit-?)
                WHERE username = ?
            """,
            (token_used,username)
        )

def log_request(username:str, latency_ms:float, tokens_used: int, status_code:int) -> None:
    with connect_help() as conn:
        conn.execute(
            "INSERT INTO request_logs (username, latency_ms, tokens_used, status_code) VALUES (?,?,?,?)",
            (username,latency_ms,tokens_used,status_code)
        )

def get_recent_logs(username: str, limit:int = 5) -> list[dict]: # why is there limit = 5? what am i storing
    with connect_help() as conn:
        rows = conn.execute(
            """
            SELECT 
            latency_ms, tokens_used, status_code, created_at 
            FROM request_logs 
            WHERE username = ? 
            ORDER BY id DESC LIMIT ?
            """,
            (username, limit)
        ).fetchall()
    return [dict(row) for row in rows] # this is how return is different in python then in cpp
