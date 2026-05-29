import streamlit as st


def render_results(results: list[dict], refined_query: str | None = None) -> None:
    if refined_query:
        st.info(f"Query refined to: **{refined_query}**")

    if not results:
        st.warning("No results found.")
        return

    st.success(f"Found **{len(results)}** results")

    for res in results:
        with st.container():
            col1, col2 = st.columns([8, 2])
            with col1:
                st.markdown(f"**#{res['rank']} — {res.get('title', res['doc_id'])}**")
                if res.get("snippet"):
                    st.markdown(res["snippet"])
                else:
                    st.caption(f"Document ID: `{res['doc_id']}`")
            with col2:
                st.metric("Score", f"{res['score']:.4f}")
            st.divider()
