from database.db import add_ticket


def create_support_ticket(customer_id, subject, description, session_id=None):
    ticket_id = add_ticket(
        customer_id=customer_id,
        subject=subject,
        description=description,
        session_id=session_id
    )

    return {
        "success": True,
        "ticket_id": ticket_id,
        "status": "Open",
        "message": "Support ticket created successfully."
    }
