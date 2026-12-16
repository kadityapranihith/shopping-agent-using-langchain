# Shopping Agent Using LangChain

An AI-powered grocery/store shopping assistant built with **LangChain**, **Groq**, **SQLite**, and a minimalist black-and-white **Streamlit** UI. Users can search for products using natural-language text or by uploading a product image, inspect customer ratings, and confirm orders.

## Features

- **Text & Filter Search:** Search products in `store.db` by keyword, maximum price, and organic status (`search_products`).
- **Image Search:** Upload a product photo (`.png`, `.jpg`, `.jpeg`, `.webp`) instead of typing a product name—`describe_product_image` extracts product attributes with a vision model and searches the catalog automatically.
- **Product Ratings:** Aggregates average ratings and review counts from the `reviews` table via `reviews_api.py` (`get_rating`).
- **Order Checkout:** Saves confirmed orders into the `orders` table in `store.db` (`checkout`) only after explicit user confirmation.
- **Black & White Streamlit UI:** Clean monochrome chat interface (`app.py`) supporting multi-turn conversations, image upload search, recent orders, and an expandable store catalog.

## Project Structure

```text
shopping-agent-project/
├── app.py                # Monochrome Streamlit web UI (text chat + image upload)
├── shopping_agent.py     # LangChain agent, tools, and Groq LLM/vision setup
├── reviews_api.py        # SQLite helper functions for product ratings
├── store.db              # SQLite database (products, reviews, orders)
├── pyproject.toml        # Project metadata and dependencies
├── uv.lock               # Locked dependency graph
└── README.md
```

## Models Used

- **Agent LLM:** `openai/gpt-oss-20b` via `ChatGroq`
- **Vision Model:** `qwen/qwen3.8-27b` via `ChatGroq`

## Setup

### 1. Prerequisites
- Python `>= 3.14`
- [`uv`](https://docs.astral.sh/uv/) package manager
- A Groq API key

### 2. Install dependencies
```powershell
uv sync
```

### 3. Configure environment variables
Create a `.env` file in the project root:
```env
GROQ_API_KEY=your_groq_api_key_here
```

## Running the App

### Launch the Streamlit UI
```powershell
uv run streamlit run app.py
```

### Run the agent script directly
```powershell
uv run python shopping_agent.py
```
