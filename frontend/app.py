
from urllib.parse import urlparse

import requests
import streamlit as st

from api_errors import format_api_error
from catalog import show_catalog
from dashboard import show_dashboard
from frontend_env import get_api_url


API_URL = get_api_url()

st.set_page_config(
    page_title="TechWatch AI",
    page_icon="🔎",
    layout="wide",
)

st.title("🔎 TechWatch AI")
st.caption("Plateforme intelligente de veille technologique")


# ============================================================
# CONFIGURATION ET COMMUNICATION AVEC FASTAPI
# ============================================================

def call_api(endpoint, payload):
    """Envoie une requête POST à FastAPI et sécurise la réponse."""

    try:
        response = requests.post(
            f"{API_URL}/{endpoint}",
            json=payload,
            timeout=180,
        )
        response.raise_for_status()

    except requests.RequestException as error:
        st.error(
            format_api_error(
                error,
                "La requête FastAPI a échoué",
            )
        )
        return None

    try:
        result = response.json()

    except ValueError:
        st.error("FastAPI a renvoyé une réponse JSON invalide.")
        return None

    return result


# ============================================================
# VALIDATION DES DONNÉES
# ============================================================

def _article_url(value):
    """Vérifie qu'une URL HTTP/HTTPS est correctement formée."""

    if not isinstance(value, str) or not value.strip():
        return False

    value = value.strip()

    if any(character.isspace() for character in value):
        return False

    try:
        parsed = urlparse(value)
        _ = parsed.port

        return (
            parsed.scheme.lower() in {"http", "https"}
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
        )

    except ValueError:
        return False


def _valid_number(value):
    """Vérifie qu'une valeur numérique est exploitable."""

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and value == value
        and value not in (float("inf"), float("-inf"))
    )


def _safe_text(value, default):
    """Retourne un texte valide ou une valeur par défaut."""

    if isinstance(value, str) and value.strip():
        return value.strip()

    return default


# ============================================================
# AFFICHAGE DES SOURCES DE L'ASSISTANT
# ============================================================

def _show_sources(sources):
    """Affiche uniquement les sources correctement structurées."""

    if not isinstance(sources, list):
        st.info("Aucune source valide n'a été fournie.")
        return

    valid_sources = [
        source
        for source in sources
        if isinstance(source, dict)
    ]

    if not valid_sources:
        st.info("Aucune source n’a été fournie.")
        return

    with st.expander("Articles récupérés"):

        for index, source in enumerate(valid_sources, start=1):

            title = _safe_text(
                source.get("title"),
                "Source sans titre",
            )

            number = source.get("number", index)

            if (
                not isinstance(number, int)
                or isinstance(number, bool)
                or number < 1
            ):
                number = index

            st.write(f"[{number}] {title}")

            distance = source.get("distance")

            if _valid_number(distance):
                st.caption(f"Distance : {distance:.4f}")

            url = source.get("url")

            if _article_url(url):
                st.link_button(
                    "Lire la source",
                    url.strip(),
                )


# ============================================================
# NAVIGATION
# ============================================================

with st.sidebar:

    st.header("Navigation")

    page = st.radio(
        "Fonctionnalités",
        [
            "Tableau de bord",
            "Catalogue RSS",
            "Assistant IA",
            "Recherche sémantique",
            "Analyse d'article",
        ],
    )

    st.divider()

    st.caption("TechWatch AI - Version 1.0")
    st.caption("Yassine Benkassou & Aymen Abouzya")


# ============================================================
# 1. TABLEAU DE BORD
# ============================================================

if page == "Tableau de bord":

    show_dashboard(API_URL)


# ============================================================
# 2. CATALOGUE RSS
# ============================================================

elif page == "Catalogue RSS":

    show_catalog(API_URL)


# ============================================================
# 3. ASSISTANT IA
# ============================================================

elif page == "Assistant IA":

    st.header("Assistant intelligent")
    st.info("Posez une question sur les articles indexés.")

    # Initialisation de l'historique
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Protection contre un historique mal formé
    if not isinstance(st.session_state.messages, list):
        st.session_state.messages = []

    # Effacer la conversation
    if st.button("Effacer la conversation"):
        st.session_state.messages = []
        st.rerun()

    # Affichage de l'historique
    for message in st.session_state.messages:

        if not isinstance(message, dict):
            continue

        role = message.get("role")
        content = message.get("content")

        if (
            role not in {"user", "assistant"}
            or not isinstance(content, str)
        ):
            continue

        with st.chat_message(role):

            st.markdown(content)

            if role == "assistant":
                _show_sources(message.get("sources", []))

    # Saisie d'une nouvelle question
    question = st.chat_input("Posez votre question...")

    if question and question.strip():

        question = question.strip()

        # Enregistrement du message utilisateur
        st.session_state.messages.append(
            {
                "role": "user",
                "content": question,
            }
        )

        with st.chat_message("user"):
            st.write(question)

        # Appel de l'assistant IA
        with st.chat_message("assistant"):

            with st.spinner("Analyse des articles..."):

                result = call_api(
                    "chat",
                    {
                        "question": question,
                        "limit": 3,
                    },
                )

            if result is not None:

                if not isinstance(result, dict):

                    st.error(
                        "La réponse de l’assistant est invalide."
                    )

                else:

                    answer = result.get("answer")

                    if (
                        not isinstance(answer, str)
                        or not answer.strip()
                    ):

                        st.error(
                            "La réponse de l’assistant est incomplète."
                        )

                    else:

                        answer = answer.strip()

                        st.markdown(answer)

                        sources = result.get("sources", [])

                        if not isinstance(sources, list):
                            sources = []

                        _show_sources(sources)

                        # Enregistrement de la réponse
                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": answer,
                                "sources": sources,
                            }
                        )


# ============================================================
# 4. RECHERCHE SÉMANTIQUE
# ============================================================

elif page == "Recherche sémantique":

    st.header("Recherche sémantique")

    query = st.text_input(
        "Que recherchez-vous ?"
    )

    limit = st.slider(
        "Nombre de résultats",
        1,
        10,
        3,
    )

    if st.button("Rechercher"):

        if not query.strip():

            st.warning("Veuillez saisir une recherche.")

        else:

            with st.spinner("Recherche des articles..."):

                result = call_api(
                    "search",
                    {
                        "query": query.strip(),
                        "limit": limit,
                    },
                )

            if result is not None:

                if not isinstance(result, dict):

                    st.error(
                        "La réponse de recherche est invalide."
                    )

                else:

                    results = result.get("results", [])

                    if not isinstance(results, list):

                        st.error(
                            "La réponse de recherche est incomplète."
                        )

                    else:

                        valid_results = [
                            article
                            for article in results
                            if isinstance(article, dict)
                        ]

                        if not valid_results:

                            st.info(
                                "Aucun article ne correspond à la recherche."
                            )

                        else:

                            count = result.get(
                                "count",
                                len(valid_results),
                            )

                            if (
                                not isinstance(count, int)
                                or isinstance(count, bool)
                                or count < 0
                            ):
                                count = len(valid_results)

                            st.metric(
                                "Articles trouvés",
                                count,
                            )

                            # Affichage des résultats
                            for article in valid_results:

                                with st.container(border=True):

                                    title = _safe_text(
                                        article.get("title"),
                                        "Sans titre",
                                    )

                                    st.subheader(title)

                                    category = article.get("category")

                                    if isinstance(category, str) and category.strip():
                                        st.caption(category.strip())

                                    content = article.get("content")

                                    if isinstance(content, str) and content.strip():
                                        st.write(content)

                                    distance = article.get("distance")

                                    if _valid_number(distance):
                                        st.caption(
                                            f"Distance : {distance:.4f}"
                                        )

                                    url = article.get("url")

                                    if _article_url(url):

                                        st.link_button(
                                            "Lire l'article",
                                            url.strip(),
                                        )


# ============================================================
# 5. ANALYSE INTELLIGENTE D'UN ARTICLE
# ============================================================

elif page == "Analyse d'article":

    st.header("Analyse intelligente d'un article")

    title = st.text_input(
        "Titre de l'article"
    )

    content = st.text_area(
        "Contenu de l'article",
        height=220,
    )

    if st.button("Analyser l'article"):

        if not title.strip() or not content.strip():

            st.warning(
                "Renseignez le titre et le contenu."
            )

        else:

            with st.spinner("Analyse avec Gemini..."):

                result = call_api(
                    "analyze",
                    {
                        "title": title.strip(),
                        "content": content.strip(),
                    },
                )

            if result is not None:

                if not isinstance(result, dict):

                    st.error(
                        "La réponse de l’analyse est invalide."
                    )

                else:

                    # ----------------------------------------
                    # SCORE DE PERTINENCE
                    # ----------------------------------------

                    score = result.get("score")

                    valid_score = (
                        _valid_number(score)
                        and 0 <= score <= 100
                    )

                    category = _safe_text(
                        result.get("category"),
                        "Non disponible",
                    )

                    columns = st.columns(2)

                    columns[0].metric(
                        "Score de pertinence",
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

                    if valid_score:
                        st.progress(score / 100)

                    # ----------------------------------------
                    # RÉSUMÉ AUTOMATIQUE
                    # ----------------------------------------

                    st.subheader("Résumé automatique")

                    summary = _safe_text(
                        result.get("summary"),
                        "Résumé indisponible.",
                    )

                    st.write(summary)

                    # ----------------------------------------
                    # MOTS-CLÉS
                    # ----------------------------------------

                    st.subheader("Mots-clés")

                    keywords = result.get("keywords")

                    if isinstance(keywords, list):

                        valid_keywords = [
                            item.strip()
                            for item in keywords
                            if isinstance(item, str) and item.strip()
                        ]

                        if valid_keywords:
                            st.write(", ".join(valid_keywords))
                        else:
                            st.write("Aucun mot-clé disponible.")

                    else:

                        st.write("Non renseignés")

                    # ----------------------------------------
                    # ÉVALUATION DÉTAILLÉE
                    # ----------------------------------------

                    details = result.get("score_details")

                    if isinstance(details, dict):

                        st.subheader("Évaluation détaillée")

                        criteria = {
                            "technology": ("Technologie", 40),
                            "importance": ("Importance", 30),
                            "innovation": ("Innovation", 20),
                            "professional": ("Utilité professionnelle", 10),
                        }

                        for key, (label, maximum) in criteria.items():

                            value = details.get(key)

                            if (
                                _valid_number(value)
                                and 0 <= value <= maximum
                            ):

                                st.write(
                                    f"{label} : {value}/{maximum}"
                                )

                                st.progress(value / maximum)
