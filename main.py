
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field, EmailStr
from typing import Literal

from dotenv import load_dotenv
load_dotenv()

from app.database import Base, engine, get_db
from app.models import User
from app.auth import create_token, hash_value, verify_password
from app.agent import chat_with_twiggy

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Twiggy Genie",
    description="AI Food Ordering Platform",
    version="1.0.0"
)

security = HTTPBearer()


class EvalProfile(BaseModel):
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: float = Field(gt=0)


class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str = Field(min_length=8)
    diet: Literal["veg", "nonveg", "jain"] = "veg"
    allergens: list[str] = Field(default_factory=list)
    city: str = "Mathura"
    budget: float = Field(default=500, gt=0)
    address: str = ""


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    history: list[dict] = Field(default_factory=list)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    token = credentials.credentials
    token_hash = hash_value(token)

    user = db.query(User).filter(
        User.token_hash == token_hash
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired authentication token"
        )

    return user


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie",
        "status": "running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/api/eval/token")
def create_eval_token(
    profile: EvalProfile,
    db: Session = Depends(get_db)
):
    token, token_hash = create_token()

    user = User(
        name="Evaluation User",
        diet=profile.diet,
        allergens=";".join(profile.allergens),
        city=profile.city,
        budget=profile.budget,
        token_hash=token_hash
    )

    db.add(user)
    db.commit()

    return {
        "message": "Evaluation token created",
        "token": token,
        "token_type": "bearer"
    }


@app.post("/api/signup")
def signup(
    data: SignupRequest,
    db: Session = Depends(get_db)
):
    existing = db.query(User).filter(
        User.email == str(data.email)
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Email already registered"
        )

    token, token_hash = create_token()

    user = User(
        name=data.name,
        email=str(data.email),
        password_hash=hash_value(data.password),
        token_hash=token_hash,
        diet=data.diet,
        allergens=";".join(data.allergens),
        city=data.city,
        budget=data.budget,
        address=data.address
    )

    db.add(user)
    db.commit()

    return {
        "message": "Signup successful",
        "token": token,
        "token_type": "bearer"
    }


@app.post("/api/login")
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.email == str(data.email)
    ).first()

    if (
        not user
        or not user.password_hash
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token, token_hash = create_token()
    user.token_hash = token_hash
    db.commit()

    return {
        "message": "Login successful",
        "token": token,
        "token_type": "bearer"
    }


@app.get("/api/profile")
def profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "name": current_user.name,
        "email": current_user.email,
        "diet": current_user.diet,
        "allergens": current_user.allergens,
        "city": current_user.city,
        "budget": current_user.budget,
        "address": current_user.address
    }


@app.post("/api/chat")
async def chat(
    data: ChatRequest,
    current_user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    try:
        reply = await chat_with_twiggy(
            message=data.message,
            token=credentials.credentials,
            history=data.history
        )

        return {
            "success": True,
            "user": current_user.name,
            "reply": reply
        }

    except Exception as e:
        print("CHAT ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="AI chat service encountered an error."
        )
