
import re

from graph.state import SupportState
from agents.intent_agent import detect_intent
from agents.knowledge_agent import knowledge_agent
from agents.action_agent import action_agent
from tools.ticket_tools import create_support_ticket


def intent_node(state: SupportState):
    customer_message = state["customer_message"]
    chat_history = state.get("chat_history", [])

    intent = detect_intent(
        customer_message,
        chat_history
    )

    print("Detected Intent:", intent)

    return {"intent": intent}


def knowledge_node(state: SupportState):
    customer_message = state["customer_message"]
    chat_history = state.get("chat_history", [])

    result = knowledge_agent(
        customer_message,
        chat_history
    )

    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "needs_human": result.get("needs_human", False)
    }


def action_node(state: SupportState):
    intent = state["intent"]
    customer_message = state["customer_message"]
    chat_history = state.get("chat_history", [])

    order_id = None

    if intent == "order_status":

        # First check the latest customer message
        match = re.search(
            r"\bORD\d+\b",
            customer_message,
            re.IGNORECASE
        )

        if match:
            order_id = match.group(0).upper()

        else:
            # Search previous conversation messages
            for message in reversed(chat_history):
                match = re.search(
                    r"\bORD\d+\b",
                    message["content"],
                    re.IGNORECASE
                )

                if match:
                    order_id = match.group(0).upper()
                    break

    result = action_agent(
        intent=intent,
        customer_message=customer_message,
        order_id=order_id,
        session_id=state.get("session_id")
    )

    needs_human = intent == "order_status" and not result.get("success", True)

    return {
        "answer": result["message"],
        "needs_human": needs_human
    }


def escalation_node(state: SupportState):
    customer_message = state["customer_message"]
    session_id = state.get("session_id")

    result = create_support_ticket(
        customer_id="CUST1001",
        subject="Human Escalation Requested",
        description=customer_message,
        session_id=session_id
    )

    handoff = (
        f"I've forwarded this to a human support agent "
        f"(Ticket ID: {result['ticket_id']}), and they will follow up shortly."
    )

    existing_answer = (state.get("answer") or "").strip()

    if existing_answer:
        answer = f"{existing_answer}\n\n{handoff}"
    else:
        answer = (
            "I understand you need assistance from a human support "
            f"representative. {handoff}"
        )

    return {"answer": answer}
