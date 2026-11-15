import random
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Dict

PORT = 25565
CODE_LEN = 6
SESSION_TTL = 1
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

class HostRequest(BaseModel):
    port: int = Field(PORT)

class SessionInfo(BaseModel):
    ip_address: str
    port: int
    created_at: datetime
    last_seen: datetime
    is_full: bool = False

class HostResponse(BaseModel):
    code: str

class JoinResponse(BaseModel):
    ip_address: str
    port: int

sessions: Dict[str, SessionInfo] = {}


def generate_code() -> str:
    while True:
        code = "".join(random.choices(CHARS, k=CODE_LEN))
        if code not in sessions:
            return code


async def cleanup_expired_sessions():
    while True:
        now = datetime.now()
        expired_codes = []

        for code, info in sessions.items():
            if now - info.last_seen > timedelta(minutes=SESSION_TTL):
                expired_codes.append(code)
        for code in expired_codes:
            sessions.pop(code)
            print(f"\t\t[Cleanup] Session {code} expired")

        await asyncio.sleep(1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    cleanup_task = asyncio.create_task(cleanup_expired_sessions())
    yield
    cleanup_task.cancel()


app = FastAPI(title="Godot Relay Api", lifespan=lifespan)


@app.post("/host", response_model=HostResponse)
async def host_game(body: HostRequest, request: Request):
    client_ip = request.client.host

    old_code = None
    for code, info in sessions.items():
        if info.ip_address == client_ip and info.port == body.port:
            old_code = code
            break
    if old_code:
        sessions.pop(old_code)

    code = generate_code()

    sessions[code] = SessionInfo(
        ip_address=client_ip,
        port=body.port,
        created_at=datetime.now(),
        last_seen=datetime.now(),
    )

    if old_code:
        print(f"\t\t[Rehost] Replaced old session {old_code} -> {code}")
    else:
        print(f"\t\t[Host] Created session {code} for {client_ip}:{body.port}")
    return HostResponse(code=code)

@app.get("/join/{code}", response_model=JoinResponse)
async def join_game(code: str):
    code = code.upper()

    if code not in sessions:
        raise HTTPException(status_code=404)

    s = sessions[code]

    if s.is_full:
        print(f"\t\t[Failed join] {code} is full")
        raise HTTPException(status_code=403)

    s.is_full = True
    print(f"\t\t[Join] {code}")
    return JoinResponse(ip_address=s.ip_address, port=s.port)


@app.delete("/close/{code}")
async def close_game(code: str):
    code = code.upper()
    if code not in sessions:
        raise HTTPException(status_code=404)
    sessions.pop(code)
    print(f"\t\t[Close session] {code}")
    return {"msg": "OK"}


@app.post("/leave/{code}")
async def close_game(code: str):
    code = code.upper()
    if code in sessions:
        sessions[code].is_full = False
        print(f"\t\t[Leave] {code}")
    return {"msg": "OK"}


@app.post("/heartbeat/{code}")
async def heartbeat(code: str):
    code = code.upper()
    if code not in sessions:
        raise HTTPException(status_code=404)
    sessions[code].last_seen = datetime.now()
    return {"msg": "OK"}


@app.get("/debug/sessions")
async def get_all_sessions():
    return sessions

