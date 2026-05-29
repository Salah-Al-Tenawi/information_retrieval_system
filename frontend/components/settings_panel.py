import streamlit as st


def render_settings() -> dict:
    with st.sidebar:
        st.header("Search Settings")

        dataset = st.selectbox("Dataset", ["robust04", "trec-news"], key="dataset")

        model = st.selectbox(
            "Retrieval Model",
            ["tfidf", "bm25", "bert", "word2vec", "hybrid_serial", "hybrid_parallel"],
            format_func=lambda m: {
                "tfidf": "TF-IDF (VSM)",
                "bm25": "BM25",
                "bert": "BERT (Dense)",
                "word2vec": "Word2Vec",
                "hybrid_serial": "Hybrid — Serial (cascade)",
                "hybrid_parallel": "Hybrid — Parallel (RRF fusion)",
            }.get(m, m),
            key="model",
        )

        top_k = st.slider("Results to return (top-k)", 5, 50, 10, key="top_k")

        bm25_k1, bm25_b = 1.5, 0.75
        if model == "bm25":
            st.subheader("BM25 Parameters")
            bm25_k1 = st.slider("k1 (term frequency saturation)", 0.5, 3.0, 1.5, 0.1)
            bm25_b = st.slider("b (document length normalization)", 0.0, 1.0, 0.75, 0.05)

        st.subheader("Query Refinement")
        use_refinement = st.checkbox("Enable query refinement", value=False)
        correct_spelling = st.checkbox("Spell correction", value=True)
        expand_synonyms = st.checkbox("Synonym expansion", value=False)

    return {
        "dataset": dataset,
        "model": model,
        "top_k": top_k,
        "bm25_k1": bm25_k1,
        "bm25_b": bm25_b,
        "use_query_refinement": use_refinement,
        "correct_spelling": correct_spelling,
        "expand_synonyms": expand_synonyms,
    }
