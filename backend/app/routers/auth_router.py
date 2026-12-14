from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from app.auth import create_access_token, get_current_user, verify_password
from app.database import db_session

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginRequest(BaseModel):
    username: str
    password: str


@router.post("/login")
def login(body: LoginRequest):
    with db_session() as conn:
        user = conn.execute(
            "SELECT id, username, password_hash, full_name, role, department, privacy_acknowledged FROM users WHERE username = ?",
            (body.username.strip(),),
        ).fetchone()

    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    token = create_access_token(user["id"], user["username"], user["role"])
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user["id"],
            "username": user["username"],
            "full_name": user["full_name"],
            "role": user["role"],
            "department": user["department"],
            "privacy_acknowledged": bool(user["privacy_acknowledged"]),
        },
    }


@router.get("/me")
def me(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user["id"],
        "username": current_user["username"],
        "full_name": current_user["full_name"],
        "role": current_user["role"],
        "department": current_user["department"],
        "privacy_acknowledged": bool(current_user["privacy_acknowledged"]),
    }


@router.post("/acknowledge-privacy")
def acknowledge_privacy(current_user: dict = Depends(get_current_user)):
    with db_session() as conn:
        conn.execute(
            "UPDATE users SET privacy_acknowledged = 1 WHERE id = ?",
            (current_user["id"],),
        )
    return {"privacy_acknowledged": True}
