from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.services.chat_bot import chatbot_service
from app.schemas.chat import ChatQuery, ChatResponse, ChatHistoryItem
from app.models.chat import ChatHistory
from app.models.user import User
from app.routes.auth import oauth2_scheme
from jose import jwt
from app.config import settings
from typing import List

router = APIRouter(prefix="/chat", tags=["chat"])

from fastapi import Request

def get_current_user(request: Request, db: Session = Depends(get_db)):
    auth_header = request.headers.get("Authorization")
    token = None
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        
    if token:
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            email: str = payload.get("sub")
            if email:
                user = db.query(User).filter(User.email == email).first()
                if user:
                    return user
        except Exception:
            pass
            
    # Fallback to Guest User
    guest_user = db.query(User).filter(User.email == "guest@example.com").first()
    if not guest_user:
        guest_user = User(email="guest@example.com", full_name="Guest User", hashed_password="guest_password")
        db.add(guest_user)
        db.commit()
        db.refresh(guest_user)
    return guest_user

@router.post("/query", response_model=ChatResponse)
def chat_query(query_data: ChatQuery, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Get previous history for context (limit to last 5 messages)
    history_items = db.query(ChatHistory).filter(ChatHistory.user_id == current_user.id).order_by(ChatHistory.timestamp.desc()).limit(5).all()
    
    chat_history = []
    for item in reversed(history_items):
        chat_history.append({"role": "user", "content": item.query})
        chat_history.append({"role": "assistant", "content": item.response})
    
    # Get AI response
    ai_response = chatbot_service.get_chat_response(query_data.query, chat_history)
    
    # Save to history
    new_chat = ChatHistory(user_id=current_user.id, query=query_data.query, response=ai_response)
    db.add(new_chat)
    db.commit()
    
    return {"response": ai_response}

@router.get("/history", response_model=List[ChatHistoryItem])
def get_chat_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(ChatHistory).filter(ChatHistory.user_id == current_user.id).order_by(ChatHistory.timestamp.desc()).all()
