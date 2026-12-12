from pydantic import BaseModel,Field
from typing import Literal

class TicketClassification(BaseModel):

    category: Literal[
        "technical",
        "billing",
        "account",
        "general"
    ]

    priority: Literal[
        "low",
        "medium",
        "high",
        "critical"
    ]

    sentiment: Literal[
        "positive",
        "neutral",
        "negative"
    ]

    summary: str = Field(
        min_length=10,
        max_length=250
    )
class ChatRequest(BaseModel):
    message: str