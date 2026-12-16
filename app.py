import os
import sqlite3
import tempfile
from typing import Any

import streamlit as st
from groq import BadRequestError

from reviews_api import get_ratings_for_products
from shopping_agent import DB_PATH, agent

st.set_page_config(
    page_title="Shopping Agent",
    page_icon="◻",
    layout="centered",
)

MONOCHROME_CSS = """
<style>
    /* Pure black & white monochrome theme */
    :root {
        --bg-primary: #000000;
        --bg-surface: #0d0d0d;
        --bg-elevated: #161616;
        --text-primary: #ffffff;
        --text-muted: #a3a3a3;
        --border-color: #2e2e2e;
        --border-strong: #ffffff;
    }

    [data-testid="stDecoration"] {
        display: none;
    }

    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stHeader"] {
        background-color: var(--bg-primary);
        color: var(--text-primary);
    }

    [data-testid="stSidebar"] {
        background-color: var(--bg-surface);
        border-right: 1px solid var(--border-color);
        color: var(--text-primary);
    }

    [data-testid="stSidebar"] * {
        color: var(--text-primary);
    }

    h1, h2, h3, p, label, span, div {
        color: var(--text-primary);
    }

    .muted-caption {
        color: var(--text-muted);
        font-size: 0.9rem;
        margin-bottom: 1rem;
    }

    /* Bordered containers & expanders */
    [data-testid="stVerticalBlockBorderWrapper"] > div {
        background-color: var(--bg-surface);
        border-color: var(--border-color) !important;
        border-radius: 8px;
    }

    [data-testid="stExpander"] {
        background-color: var(--bg-surface);
        border: 1px solid var(--border-color);
        border-radius: 8px;
    }

    /* Inputs & file uploader */
    [data-testid="stFileUploaderDropzone"] {
        background-color: var(--bg-elevated);
        border: 1px dashed var(--border-color);
        color: var(--text-primary);
    }

    input, textarea {
        background-color: var(--bg-elevated) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }

    [data-testid="stChatInput"] {
        background-color: var(--bg-primary);
    }

    [data-testid="stChatInput"] textarea {
        background-color: var(--bg-elevated) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-color) !important;
    }

    /* Buttons: high-contrast black/white */
    .stButton > button[kind="primary"] {
        background-color: #ffffff;
        color: #000000 !important;
        border: 1px solid #ffffff;
        font-weight: 600;
    }

    .stButton > button[kind="primary"] * {
        color: #000000 !important;
    }

    .stButton > button[kind="primary"]:hover {
        background-color: #e5e5e5;
        border-color: #e5e5e5;
    }

    .stButton > button[kind="secondary"] {
        background-color: #000000;
        color: #ffffff !important;
        border: 1px solid #ffffff;
    }

    .stButton > button[kind="secondary"]:hover {
        background-color: #1f1f1f;
    }

    /* Chat messages */
    [data-testid="stChatMessage"] {
        background-color: var(--bg-surface);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
    }

    hr {
        border-color: var(--border-color);
    }
</style>
"""

st.markdown(MONOCHROME_CSS, unsafe_allow_html=True)


def run_agent(history_messages: list[dict[str, str]], retries: int = 3) -> str:
    """Invoke the shopping agent with retries for occasional Groq parse glitches."""
    last_error: Exception | None = None
    for _ in range(retries):
        try:
            result = agent.invoke({"messages": history_messages})
            content = result["messages"][-1].content
            if isinstance(content, str) and content.strip():
                return content.strip()
        except BadRequestError as exc:
            last_error = exc
    if last_error is not None:
        raise last_error
    raise RuntimeError("The model returned an empty response. Please try again.")


def get_store_summary() -> tuple[list[str], list[tuple[Any, ...]]]:
    """Fetch distinct product categories and recent orders from store.db."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    categories = [
        row[0]
        for row in cursor.execute(
            "SELECT DISTINCT category FROM products ORDER BY category"
        ).fetchall()
    ]
    orders = cursor.execute(
        "SELECT id, product_name, price, ordered_at FROM orders ORDER BY id DESC LIMIT 5"
    ).fetchall()
    conn.close()
    return categories, orders


def get_catalog_preview() -> list[dict[str, Any]]:
    """Load products with ratings from reviews_api for quick reference."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    rows = cursor.execute(
        "SELECT id, name, category, price, is_organic FROM products ORDER BY id"
    ).fetchall()
    conn.close()

    ratings = {
        item["product_id"]: item
        for item in get_ratings_for_products([row[0] for row in rows])
    }
    return [
        {
            "ID": row[0],
            "Product": row[1],
            "Category": row[2],
            "Price": f"${row[3]:.2f}",
            "Organic": "Yes" if row[4] else "No",
            "Rating": f"{ratings[row[0]]['average_rating']} ({ratings[row[0]]['review_count']})",
        }
        for row in rows
    ]


def to_llm_history(messages: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Strip UI-only fields like image bytes before sending history to the agent."""
    return [{"role": m["role"], "content": m["content"]} for m in messages]


if "messages" not in st.session_state:
    st.session_state.messages = []

# Sidebar: controls, categories, catalog preview, and recent orders
with st.sidebar:
    st.title("STORE")
    if st.button("New Chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()

    categories, recent_orders = get_store_summary()

    st.divider()
    st.subheader("Categories")
    st.caption(", ".join(categories) if categories else "No categories found.")

    st.divider()
    st.subheader("Recent Orders")
    if recent_orders:
        for order_id, name, price, ordered_at in recent_orders:
            st.markdown(f"**#{order_id}** {name} — ${price:.2f}  \n`{ordered_at}`")
    else:
        st.caption("No orders placed yet.")

    st.divider()
    with st.expander("View Full Catalog"):
        st.dataframe(get_catalog_preview(), width="stretch", hide_index=True)

# Main header
st.title("Shopping Agent")
st.markdown(
    '<div class="muted-caption">Search by typing below, or upload a product photo instead of typing a name.</div>',
    unsafe_allow_html=True,
)

# Image upload option (instead of typing product name)
with st.container(border=True):
    st.markdown("**Search by Image**")
    uploaded_file = st.file_uploader(
        "Upload a product image instead of typing a product name",
        type=["png", "jpg", "jpeg", "webp"],
        label_visibility="collapsed",
    )
    if uploaded_file is not None:
        col_img, col_opts = st.columns([1, 2])
        with col_img:
            st.image(uploaded_file, width="stretch")
        with col_opts:
            image_note = st.text_input(
                "Optional filters (e.g. under $20, minimum rating 4.5)",
                placeholder="Optional: under $20, organic only...",
            )
            search_img_btn = st.button(
                "Search with Image",
                type="primary",
                width="stretch",
            )

        if search_img_btn:
            image_bytes = uploaded_file.getvalue()
            suffix = os.path.splitext(uploaded_file.name)[1] or ".png"
            tmp_path = ""
            display_text = (
                f"Uploaded product image ({uploaded_file.name})"
                + (f" — {image_note.strip()}" if image_note.strip() else "")
            )

            try:
                with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                    tmp.write(image_bytes)
                    tmp_path = tmp.name

                prompt_for_agent = (
                    f"The user uploaded a product image at path: {tmp_path}. "
                    "Use describe_product_image first, then search_products and get_rating."
                )
                if image_note.strip():
                    prompt_for_agent += f" Additional user preferences: {image_note.strip()}"

                history_for_run = to_llm_history(st.session_state.messages) + [
                    {"role": "user", "content": prompt_for_agent}
                ]

                with st.spinner("Analyzing image and searching store..."):
                    reply = run_agent(history_for_run)

                st.session_state.messages.append(
                    {
                        "role": "user",
                        "content": display_text,
                        "image_bytes": image_bytes,
                    }
                )
                st.session_state.messages.append({"role": "assistant", "content": reply})
                st.rerun()
            except Exception as exc:
                st.error(f"Could not process image search: {exc}")
            finally:
                if tmp_path and os.path.exists(tmp_path):
                    os.remove(tmp_path)

# Render chat history
for msg in st.session_state.messages:
    avatar = "◼" if msg["role"] == "user" else "◻"
    with st.chat_message(msg["role"], avatar=avatar):
        if msg.get("image_bytes"):
            st.image(msg["image_bytes"], width=180)
        if msg["role"] == "assistant":
            st.text(msg["content"])
        else:
            st.write(msg["content"])

# Text chat input
if user_text := st.chat_input("Ask for products (e.g. 'organic honey under $20') or say 'yes' to order..."):
    st.session_state.messages.append({"role": "user", "content": user_text})
    with st.chat_message("user", avatar="◼"):
        st.write(user_text)

    with st.chat_message("assistant", avatar="◻"):
        with st.spinner("Searching..."):
            try:
                reply = run_agent(to_llm_history(st.session_state.messages))
                st.text(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
                st.rerun()
            except Exception as exc:
                st.error(f"Agent error: {exc}")
