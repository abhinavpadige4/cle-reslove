import streamlit as st
import uuid

from config import APP_NAME, STAFF_ACCESS_CODE
from database.db import (
    create_tables,
    save_message,
    get_chat_history,
    get_tickets,
    update_ticket_status,
)
from graph.workflow import support_workflow

st.set_page_config(
    page_title=APP_NAME,
    page_icon="🤖"
)

create_tables()

st.title("🤖 AI Customer Support Assistant")
st.caption("Your intelligent ShopEase customer support assistant.")


def _display_role(role):
    return "assistant" if role == "agent" else role


def render_customer():
    # Maintain session ID in browser URL
    if "session_id" not in st.query_params:
        st.query_params["session_id"] = str(uuid.uuid4())

    session_id = st.query_params["session_id"]

    col1, col2 = st.columns([4, 1])
    with col1:
        if st.button("➕ New chat"):
            st.query_params["session_id"] = str(uuid.uuid4())
            st.rerun()
    with col2:
        if st.button("🔄 Check for replies"):
            st.rerun()

    # Always render the conversation from the database so staff
    # replies show up as soon as the customer refreshes.
    history = get_chat_history(session_id)

    for message in history:
        with st.chat_message(_display_role(message["role"])):
            st.markdown(message["content"])
            if message["role"] == "agent":
                st.caption("— Support agent")

    # Accept new customer message
    if prompt := st.chat_input("How can I help you today?"):

        # Snapshot prior turns before saving the new one
        chat_history = [
            {"role": message["role"], "content": message["content"]}
            for message in history
        ]

        with st.chat_message("user"):
            st.markdown(prompt)

        save_message(session_id, "user", prompt)

        with st.chat_message("assistant"):

            with st.spinner("Understanding your request..."):

                try:
                    initial_state = {
                        "customer_message": prompt,
                        "chat_history": chat_history,
                        "session_id": session_id,
                        "intent": "",
                        "order_id": "",
                        "answer": "",
                        "sources": [],
                        "needs_human": False
                    }

                    result = support_workflow.invoke(initial_state)

                    answer = result["answer"]

                    st.markdown(answer)

                    if result["sources"]:
                        with st.expander("View Sources"):
                            for source in result["sources"]:
                                st.write(source)

                    save_message(session_id, "assistant", answer)

                except Exception as e:
                    st.error(f"Something went wrong: {e}")


def render_staff():
    st.header("🛠️ Support Queue")

    tickets = get_tickets()

    if not tickets:
        st.info("No tickets yet. Escalations and support requests will appear here.")
        return

    labels = [
        f"#{ticket['ticket_id']} · {ticket['status']} · {ticket['subject']}"
        for ticket in tickets
    ]

    index = st.selectbox(
        "Select a ticket",
        range(len(tickets)),
        format_func=lambda i: labels[i]
    )

    ticket = tickets[index]

    col1, col2, col3 = st.columns(3)
    col1.metric("Ticket", f"#{ticket['ticket_id']}")
    col2.metric("Status", ticket["status"])
    col3.metric("Customer", ticket["customer_id"])

    st.caption(f"Created: {ticket['created_at']}")
    st.write(ticket["description"])

    if not ticket["session_id"]:
        st.warning("This ticket is not linked to a live conversation.")
        return

    with st.expander("Conversation transcript", expanded=True):
        history = get_chat_history(ticket["session_id"])
        if not history:
            st.write("No transcript found for this session.")
        for message in history:
            st.markdown(f"**{_display_role(message['role']).title()}:** {message['content']}")

    with st.form(f"reply-form-{ticket['ticket_id']}", clear_on_submit=True):
        reply = st.text_area("Reply to customer")
        submitted = st.form_submit_button("Send reply")

    if submitted and reply.strip():
        save_message(ticket["session_id"], "agent", reply.strip())
        if ticket["status"] == "Open":
            update_ticket_status(ticket["ticket_id"], "In Progress")
        st.success("Reply sent. The customer will see it on their next refresh.")
        st.rerun()

    if ticket["status"] != "Resolved":
        if st.button("Mark resolved"):
            update_ticket_status(ticket["ticket_id"], "Resolved")
            st.rerun()
    else:
        if st.button("Reopen ticket"):
            update_ticket_status(ticket["ticket_id"], "Open")
            st.rerun()


role = st.sidebar.radio("View as", ["Customer", "Staff"])

if role == "Staff":
    if not st.session_state.get("staff_authed"):
        code = st.sidebar.text_input("Staff access code", type="password")
        if code and code == STAFF_ACCESS_CODE:
            st.session_state.staff_authed = True
            st.rerun()
        st.info("Staff access required — enter the access code in the sidebar.")
        st.stop()

    if st.sidebar.button("Log out"):
        st.session_state.staff_authed = False
        st.rerun()

    render_staff()
else:
    render_customer()
