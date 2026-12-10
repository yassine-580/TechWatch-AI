
from urllib.parse import urlparse

import requests
import streamlit as st
import pandas as pd

from frontend.api_errors import format_api_error
from frontend.quota_dashboard import show_quota_dashboard


@st.cache_data(ttl=60)
def _fetch_dashboard_stats(api_url):
    response = requests.get(f"{api_url}/stats", timeout=30)
    response.raise_for_status()
    return response.json()


def _valid_count(value):
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value >= 0
    )


def _valid_url(value):
    if not isinstance(value, str) or not value.strip():
        return False

    if any(character.isspace() for character in value):
        return False

    try:
        parsed = urlparse(value.strip())
        _ = parsed.port

        return (
            parsed.scheme.lower() in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )
    except ValueError:
        return False


def _safe_text(value, default):
    if isinstance(value, str) and value.strip():
        return value.strip()
    return default


def _valid_stats(stats):
    required = {
        "total_articles",
        "total_categories",
        "categories",
        "embedding_model",
        "articles",
    }

    if not isinstance(stats, dict) or not required.issubset(stats):
        return False, "incomplètes ou invalides"

    total = stats["total_articles"]
    total_categories = stats["total_categories"]
    categories = stats["categories"]
    articles = stats["articles"]

    if (
        not _valid_count(total)
        or not _valid_count(total_categories)
        or not isinstance(categories, dict)
        or not isinstance(stats["embedding_model"], str)
        or not isinstance(articles, list)
        or any(not isinstance(article, dict) for article in articles)
        or any(
            not isinstance(name, str) or not _valid_count(count)
            for name, count in categories.items()
        )
    ):
        return False, "incomplètes ou invalides"

    if (
        total_categories != len(categories)
        or sum(categories.values()) != total
        or len(articles) != total
    ):
        return False, "incohérentes"

    return True, ""


def show_dashboard(api_url):
    st.header("Tableau de bord")
    st.caption("Vue d'ensemble de votre veille technologique")

    if st.button("Actualiser les statistiques", key="refresh_dashboard"):
        _fetch_dashboard_stats.clear()

    try:
        stats = _fetch_dashboard_stats(api_url)

    except requests.RequestException as error:
        st.error(
            format_api_error(
                error,
                "Impossible de récupérer les statistiques",
            )
        )
        return

    except ValueError:
        st.error("FastAPI a renvoyé des statistiques JSON invalides.")
        return

    valid, reason = _valid_stats(stats)

    if not valid:
        st.error(f"Les statistiques reçues sont {reason}.")
        return

    total = stats["total_articles"]
    categories = stats["categories"]

    cyber_count = categories.get(
        "Cybersécurité",
        categories.get("Cybersecurite", 0),
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Articles indexés", total)
    col2.metric("Catégories", stats["total_categories"])
    col3.metric("Articles Cybersécurité", cyber_count)

    st.divider()
    st.subheader("Répartition des articles")

    if categories:
        df = pd.DataFrame(
            [
                {"Catégorie": category, "Articles": count}
                for category, count in categories.items()
            ]
        )

        col1, col2 = st.columns([2, 1])

        with col1:
            st.bar_chart(
                df,
                x="Catégorie",
                y="Articles",
                color="#3B82F6",
                alt="Nombre d'articles par catégorie",
            )

        with col2:
            for category, count in categories.items():
                percentage = count / total if total else 0
                st.write(f"{category} : {percentage:.0%}")
                st.progress(percentage)

    else:
        st.info("Aucun article indexé.")

    st.divider()
    st.subheader("Catalogue des articles")

    selected_category = st.selectbox(
        "Filtrer par catégorie",
        ["Toutes"] + sorted(categories.keys()),
    )

    articles = stats["articles"]

    if selected_category != "Toutes":
        articles = [
            article
            for article in articles
            if article.get("category") == selected_category
        ]

    st.caption(f"{len(articles)} article(s)")

    for article in articles:
        title = _safe_text(
            article.get("title"),
            "Sans titre",
        )

        category = _safe_text(
            article.get("category"),
            "Catégorie non renseignée",
        )

        with st.container(border=True):
            st.subheader(title)
            st.caption(category)

            url = article.get("url")

            if _valid_url(url):
                st.link_button(
                    "Lire l'article",
                    url.strip(),
                )

    st.divider()
    st.subheader("Configuration IA")

    st.write(
        "Modèle d'embeddings :",
        _safe_text(stats["embedding_model"], "Non renseigné"),
    )

    st.caption("Statistiques issues de ChromaDB.")

    st.divider()
    show_quota_dashboard(api_url)
