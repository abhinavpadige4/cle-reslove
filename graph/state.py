from typing import TypedDict, List

class SupportState(TypedDict):
    customer_message: str
    chat_history: List[dict]
    session_id: str
    intent: str
    order_id: str
    answer: str
    sources: List[str]
    needs_human: bool