import streamlit as st
import httpx
import os

from components.settings_panel import render_settings
from components.results_view import render_results

GATEWAY_URL = os.getenv("GATEWAY_URL", "http://localhost:8000")

st.set_page_config(
    page_title="Information Retrieval System 2026",
    page_icon="🔍",
    layout="wide",
)

st.title("Information Retrieval System 2026")
st.caption("Search across Robust04 and TREC-News datasets using TF-IDF, BM25, BERT, and Hybrid models")

settings = render_settings()

query = st.text_input("Enter your search query", placeholder="e.g. climate change effects on agriculture")

col1, col2, col3 = st.columns([2, 1, 1])
with col1:
    search_clicked = st.button("Search", type="primary", use_container_width=True)
with col2:
    if st.button("Get Suggestions", use_container_width=True) and query:
        try:
            resp = httpx.get(f"{GATEWAY_URL}/search/suggest", params={"prefix": query, "top_k": 5}, timeout=5)
            suggestions = resp.json().get("suggestions", [])
            if suggestions:
                st.write("Suggestions:", suggestions)
        except Exception:
            st.error("Suggestion service unavailable.")

if search_clicked and query:
    with st.spinner("Searching..."):
        try:
            payload = {"query": query, **settings}
            resp = httpx.post(f"{GATEWAY_URL}/search/", json=payload, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                render_results(data.get("results", []), data.get("refined_query"))
            else:
                st.error(f"Error {resp.status_code}: {resp.text}")
        except httpx.ConnectError:
            st.error("Cannot connect to the IR System gateway. Make sure services are running.")
        except Exception as e:
            st.error(f"Unexpected error: {e}")

with st.expander("System Status"):
    try:
        health = httpx.get(f"{GATEWAY_URL}/health", timeout=3).json()
        st.success(f"Gateway: {health['status']}")
    except Exception:
        st.error("Gateway unreachable")
