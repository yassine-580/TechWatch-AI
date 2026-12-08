import requests
import streamlit as st

from urllib.parse import urlparse


def show_catalog(api_url):

    st.header("Catalogue RSS")

    st.caption(
        "Consultez tous les articles collectes, "
        "analyses ou non."
    )

    try:

        response = requests.get(
            f"{api_url}/catalog",
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

    except (requests.RequestException, ValueError):

        st.error(
            "Impossible de recuperer le catalogue RSS."
        )

        return

    articles = data["articles"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Articles collectes",
        data["total_articles"]
    )

    col2.metric(
        "Articles analyses",
        data["analyzed_articles"]
    )

    col3.metric(
        "Articles indexes",
        data["indexed_articles"]
    )

    col4.metric(
        "En attente",
        data["pending_articles"]
    )

    st.divider()

    if not articles:

        st.info("Aucun article collecte.")

        return

    search = st.text_input(
        "Rechercher par titre"
    )

    sources = sorted({
        article["source"]
        for article in articles
    })

    col1, col2 = st.columns(2)

    source = col1.selectbox(
        "Source RSS",
        ["Toutes les sources"] + sources
    )

    status = col2.selectbox(
        "Etat du traitement",
        [
            "Tous les articles",
            "Analyses",
            "Indexes",
            "Non indexes",
            "En attente"
        ]
    )

    filtered = []

    for article in articles:

        if search.lower() not in article["title"].lower():
            continue

        if source != "Toutes les sources":
            if article["source"] != source:
                continue

        if status == "Analyses":
            if not article["analyzed"]:
                continue

        if status == "Indexes":
            if not article["indexed"]:
                continue

        if status == "Non indexes":
            if article["indexed"]:
                continue

        if status == "En attente":
            if article["analyzed"]:
                continue

        filtered.append(article)

    st.subheader(
        f"{len(filtered)} article(s) trouve(s)"
    )

    if not filtered:

        st.info("Aucun article ne correspond aux filtres.")

        return

    page_size = st.selectbox(
        "Articles par page",
        [10, 20, 50, 100]
    )

    total_pages = (
        len(filtered) + page_size - 1
    ) // page_size

    page = st.selectbox(
        "Page",
        list(range(1, total_pages + 1))
    )

    start = (page - 1) * page_size

    for article in filtered[start:start + page_size]:

        with st.container(border=True):

            st.subheader(article["title"])

            st.caption(
                f"{article['source']} | "
                f"{article['published']}"
            )

            if article["indexed"]:

                st.success("Analyse et indexation terminees")

            elif article["analyzed"]:

                st.warning("Analyse terminee - indexation en attente")

            else:

                st.info("En attente d'analyse")

            if article["analyzed"]:

                col1, col2 = st.columns(2)

                col1.metric(
                    "Score",
                    f"{article['score']}/100"
                )

                col2.metric(
                    "Categorie",
                    article["category"]
                )

                with st.expander("Resume automatique"):

                    st.text(article["summary"])

                    st.write("Mots-cles :")

                    st.text(
                        ", ".join(article["keywords"])
                    )

            with st.expander("Contenu RSS original"):

                st.text(
                    article["content"]
                    or "Contenu indisponible."
                )

            url = article["url"]

            try:
                parsed = urlparse(url)
                valid_url = (
                    parsed.scheme in ("http", "https")
                    and bool(parsed.netloc)
                )
            except ValueError:
                valid_url = False

            if valid_url:

                st.link_button(
                    "Lire l'article original",
                    url
                )
