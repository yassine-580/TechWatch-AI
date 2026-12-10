
from urllib.parse import urlparse

import requests
import streamlit as st

from api_errors import format_api_error


def _article_url(value):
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


def _count(data, key):
    value = data.get(key, 0)

    if (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value >= 0
    ):
        return value

    return 0


def show_catalog(api_url):
    st.header("Catalogue RSS")
    st.caption(
        "Consultez tous les articles collectés, analysés ou non."
    )

    try:
        response = requests.get(
            f"{api_url}/catalog",
            timeout=30,
        )
        response.raise_for_status()

    except requests.RequestException as error:
        st.error(
            format_api_error(
                error,
                "Impossible de récupérer le catalogue RSS",
            )
        )
        return

    try:
        data = response.json()

    except ValueError:
        st.error("FastAPI a renvoyé un catalogue JSON invalide.")
        return

    if (
        not isinstance(data, dict)
        or not isinstance(data.get("articles", []), list)
    ):
        st.error(
            "FastAPI a renvoyé un catalogue incomplet ou invalide."
        )
        return

    articles = [
        article
        for article in data.get("articles", [])
        if isinstance(article, dict)
    ]

    columns = st.columns(4)

    columns[0].metric(
        "Articles collectés",
        _count(data, "total_articles"),
    )
    columns[1].metric(
        "Articles analysés",
        _count(data, "analyzed_articles"),
    )
    columns[2].metric(
        "Articles indexés",
        _count(data, "indexed_articles"),
    )
    columns[3].metric(
        "En attente",
        _count(data, "pending_articles"),
    )

    st.divider()

    if not articles:
        st.info("Aucun article collecté.")
        return

    search = st.text_input("Rechercher par titre")

    article_sources = sorted(
        {
            _safe_text(
                article.get("source"),
                "Source inconnue",
            )
            for article in articles
        }
    )

    filters = st.columns(2)

    source = filters[0].selectbox(
        "Source RSS",
        ["Toutes les sources"] + article_sources,
    )

    status = filters[1].selectbox(
        "État du traitement",
        [
            "Tous les articles",
            "Analysés",
            "Indexés",
            "Non indexés",
            "En attente",
        ],
    )

    filtered = []
    search_term = search.casefold()

    for article in articles:
        title = _safe_text(
            article.get("title"),
            "Sans titre",
        )

        article_source = _safe_text(
            article.get("source"),
            "Source inconnue",
        )

        analyzed = article.get("analyzed") is True
        indexed = article.get("indexed") is True

        if search_term not in title.casefold():
            continue

        if (
            source != "Toutes les sources"
            and article_source != source
        ):
            continue

        if status == "Analysés" and not analyzed:
            continue

        if status == "Indexés" and not indexed:
            continue

        if status == "Non indexés" and indexed:
            continue

        if status == "En attente" and analyzed:
            continue

        filtered.append(article)

    st.subheader(
        f"{len(filtered)} article(s) trouvé(s)"
    )

    if not filtered:
        st.info("Aucun article ne correspond aux filtres.")
        return

    page_size = st.selectbox(
        "Articles par page",
        [10, 20, 50, 100],
    )

    total_pages = (
        len(filtered) + page_size - 1
    ) // page_size

    page = st.selectbox(
        "Page",
        list(range(1, total_pages + 1)),
    )

    start = (page - 1) * page_size

    for article in filtered[start : start + page_size]:
        title = _safe_text(
            article.get("title"),
            "Sans titre",
        )

        source_name = _safe_text(
            article.get("source"),
            "Source inconnue",
        )

        published = _safe_text(
            article.get("published"),
            "Date non renseignée",
        )

        analyzed = article.get("analyzed") is True
        indexed = article.get("indexed") is True

        with st.container(border=True):
            st.subheader(title)
            st.caption(f"{source_name} | {published}")

            if indexed:
                st.success(
                    "Analyse et indexation terminées"
                )
            elif analyzed:
                st.warning(
                    "Analyse terminée - indexation en attente"
                )
            else:
                st.info("En attente d'analyse")

            if analyzed:
                score = article.get("score")

                category = _safe_text(
                    article.get("category"),
                    "Catégorie non renseignée",
                )

                valid_score = (
                    isinstance(score, (int, float))
                    and not isinstance(score, bool)
                    and 0 <= score <= 100
                )

                columns = st.columns(2)

                columns[0].metric(
                    "Score",
                    (
                        f"{score}/100"
                        if valid_score
                        else "Non disponible"
                    ),
                )

                columns[1].metric(
                    "Catégorie",
                    category,
                )

                with st.expander("Résumé automatique"):
                    summary = article.get("summary")

                    st.text(
                        summary.strip()
                        if (
                            isinstance(summary, str)
                            and summary.strip()
                        )
                        else "Résumé indisponible."
                    )

                    keywords = article.get("keywords")

                    st.write("Mots-clés :")

                    st.text(
                        ", ".join(
                            item.strip()
                            for item in keywords
                            if (
                                isinstance(item, str)
                                and item.strip()
                            )
                        )
                        if isinstance(keywords, list)
                        else "Non renseignés"
                    )

            with st.expander("Contenu RSS original"):
                content = article.get("content")

                st.text(
                    content
                    if isinstance(content, str) and content
                    else "Contenu indisponible."
                )

            url = article.get("url")

            if _article_url(url):
                st.link_button(
                    "Lire l'article original",
                    url.strip(),
                )
