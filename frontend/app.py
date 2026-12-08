import os
import requests
import streamlit as st
from dashboard import show_dashboard
from catalog import show_catalog


API_URL = os.getenv(
    "TECHWATCH_API_URL",
    "http://127.0.0.1:8000/api/ai"
)

st.set_page_config(
    page_title="TechWatch AI",
    page_icon="🔎",
    layout="wide"
)

st.title("🔎 TechWatch AI")

st.caption(
    "Plateforme intelligente de veille technologique"
)


def call_api(endpoint, payload):

    try:

        response = requests.post(
            f"{API_URL}/{endpoint}",
            json=payload,
            timeout=180
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException:
        st.error(
            "Service indisponible. Verifiez FastAPI."
        )

        return None


with st.sidebar:

    st.header("Navigation")

    page = st.radio(
        "Fonctionnalites",
        [
            "Tableau de bord",
            "Catalogue RSS",
            "Assistant IA",
            "Recherche semantique",
            "Analyse d'article"
        ]
    )

    st.divider()

    st.caption("TechWatch AI - Version 1.0")
    st.caption("Yassine Benkassou & Aymen Abouzya")


if page == "Tableau de bord":

    show_dashboard(API_URL)

elif page == "Catalogue RSS":

    show_catalog(API_URL)


elif page == "Assistant IA":

    st.header("Assistant intelligent")

    st.info(
        "Posez une question sur les articles indexes."
    )

    if "messages" not in st.session_state:
        st.session_state.messages = []

    if st.button("Effacer la conversation"):
        st.session_state.messages = []
        st.rerun()

    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message.get("sources"):

                with st.expander("Articles recuperes"):

                    for source in message["sources"]:

                        st.write(
                            f"[{source['number']}] "
                            f"{source['title']}"
                        )

                        st.caption(
                            f"Distance : {source['distance']:.4f}"
                        )

                        url = source.get("url", "")

                        if url.startswith(("http://", "https://")):
                            st.markdown("[Lire la source](" + url + ")")


    question = st.chat_input(
        "Posez votre question..."
    )

    if question and question.strip():

        st.session_state.messages.append({
            "role": "user",
            "content": question
        })

        with st.chat_message("user"):
            st.write(question)

        with st.chat_message("assistant"):

            with st.spinner("Analyse des articles..."):

                result = call_api(
                    "chat",
                    {
                        "question": question,
                        "limit": 3
                    }
                )

            if result:

                st.markdown(result["answer"])

                with st.expander("Articles recuperes"):

                    for source in result["sources"]:

                        st.write(
                            f"[{source['number']}] "
                            f"{source['title']}"
                        )

                        st.caption(
                            f"Distance : {source['distance']:.4f}"
                        )

                        url = source.get("url", "")

                        if url.startswith(("http://", "https://")):
                            st.markdown("[Lire la source](" + url + ")")


                st.session_state.messages.append({
                    "role": "assistant",
                    "content": result["answer"],
                    "sources": result["sources"]
                })


elif page == "Recherche semantique":

    st.header("Recherche semantique")

    query = st.text_input(
        "Que recherchez-vous ?"
    )

    limit = st.slider(
        "Nombre de resultats",
        1, 10, 3
    )

    if st.button("Rechercher") and query.strip():

        with st.spinner("Recherche des articles..."):

            result = call_api(
                "search",
                {
                    "query": query,
                    "limit": limit
                }
            )

        if result:

            st.metric(
                "Articles trouves",
                result["count"]
            )

            for article in result["results"]:

                with st.container(border=True):

                    st.subheader(article["title"])

                    st.caption(article["category"])

                    st.write(article["content"])

                    st.caption(
                        f"Distance : {article['distance']:.4f}"
                    )


elif page == "Analyse d'article":

    st.header("Analyse intelligente d'un article")

    title = st.text_input("Titre de l'article")

    content = st.text_area(
        "Contenu de l'article",
        height=220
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
                        "title": title,
                        "content": content
                    }
                )

            if result:

                col1, col2 = st.columns(2)

                col1.metric(
                    "Score de pertinence",
                    f"{result['score']}/100"
                )

                col2.metric(
                    "Categorie",
                    result["category"]
                )

                st.progress(result["score"] / 100)

                st.subheader("Resume automatique")

                st.write(result["summary"])

                st.subheader("Mots-cles")

                st.write(
                    ", ".join(result["keywords"])
                )

                st.subheader("Evaluation detaillee")

                details = result["score_details"]

                criteria = {
                    "technology": ("Technologie", 40),
                    "importance": ("Importance", 30),
                    "innovation": ("Innovation", 20),
                    "professional": ("Utilite professionnelle", 10)
                }

                for key, (label, maximum) in criteria.items():

                    value = details[key]

                    st.write(
                        f"{label} : {value}/{maximum}"
                    )

                    st.progress(value / maximum)
