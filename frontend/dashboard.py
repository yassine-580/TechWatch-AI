import requests
import streamlit as st
import pandas as pd

from frontend.quota_dashboard import show_quota_dashboard


def show_dashboard(api_url):

    st.header("Tableau de bord")

    st.caption(
        "Vue d'ensemble de votre veille technologique"
    )

    st.button("Actualiser les statistiques")

    show_quota_dashboard(api_url)

    st.divider()

    try:

        response = requests.get(
            f"{api_url}/stats",
            timeout=30
        )

        response.raise_for_status()

        stats = response.json()

    except requests.RequestException:

        st.error(
            "Impossible de recuperer les statistiques."
        )

        return

    total = stats["total_articles"]
    categories = stats["categories"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Articles indexes",
        total
    )

    col2.metric(
        "Categories",
        stats["total_categories"]
    )

    col3.metric(
        "Articles Cybersecurite",
        categories.get("Cybersecurite", 0)
    )

    st.divider()

    st.subheader("Repartition des articles")

    if categories:

        df = pd.DataFrame([
            {
                "Categorie": category,
                "Articles": count
            }
            for category, count in categories.items()
        ])

        col1, col2 = st.columns([2, 1])

        with col1:

            st.bar_chart(
                df,
                x="Categorie",
                y="Articles",
                color="#3B82F6"
            )

        with col2:

            for category, count in categories.items():

                percentage = count / total if total else 0

                st.write(
                    f"{category} : {percentage:.0%}"
                )

                st.progress(percentage)

    else:

        st.info("Aucun article indexe.")

    st.divider()

    st.subheader("Catalogue des articles")

    selected_category = st.selectbox(
        "Filtrer par categorie",
        ["Toutes"] + sorted(categories.keys())
    )

    articles = stats["articles"]

    if selected_category != "Toutes":

        articles = [
            article
            for article in articles
            if article["category"] == selected_category
        ]

    st.caption(f"{len(articles)} article(s)")

    for article in articles:

        with st.container(border=True):

            st.subheader(article["title"])

            st.caption(article["category"])

            if article.get("url"):

                st.write(article["url"])

    st.divider()

    st.subheader("Configuration IA")

    st.write(
        "Modele d'embeddings :",
        stats["embedding_model"]
    )

    st.caption(
        "Statistiques issues de ChromaDB."
    )
