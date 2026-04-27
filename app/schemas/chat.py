from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional

class ChatQuery(BaseModel):
    query: str

class ChatResponse(BaseModel):
    response: str

class ChatHistoryItem(BaseModel):
    id: int
    query: str
    response: str
    timestamp: datetime

    class Config:
        from_attributes = True
