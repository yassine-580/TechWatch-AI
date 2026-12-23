import math

import pandas as pd
import streamlit as st

from frontend.api_client import call_api


def show_ml_dashboard(api_url):

    st.header("Classification Machine Learning")

    st.caption(
        "Classification locale des articles "
        "avec les modèles entraînés par TechWatch AI."
    )

    st.info(
        "Cette fonctionnalité fonctionne sans Gemini "
        "et sans consommation de quota Google."
    )

    with st.form("ml_classification_form"):

        title = st.text_input(
            "Titre de l'article",
            max_chars=1000,
        )

        content = st.text_area(
            "Contenu de l'article (facultatif)",
            height=200,
            max_chars=100000,
        )

        selection = st.selectbox(
            "Modèle de classification",
            [
                "Comparer V1, V2 et V3",
                "V1",
                "V2",
                "V3",
            ],
        )

        submitted = st.form_submit_button(
            "Classifier l'article",
            type="primary",
        )

    if not submitted:
        return

    if not title.strip():
        st.warning("Le titre est obligatoire.")
        return

    versions = (
        ["v1", "v2", "v3"]
        if selection == "Comparer V1, V2 et V3"
        else [selection.lower()]
    )

    results = []

    with st.spinner("Classification locale en cours..."):

        for version in versions:

            result = call_api(
                api_url,
                "classify-local",
                {
                    "title": title.strip(),
                    "content": content.strip(),
                    "model_version": version,
                },
            )

            if not isinstance(result, dict):
                continue

            probability = result.get("probability")
            margin = result.get("margin")

            if not all(
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
                and 0 <= value <= 1
                for value in (probability, margin)
            ):
                st.error("Réponse ML invalide.")
                continue

            results.append(result)

    if not results:
        st.warning("Aucun résultat disponible.")
        return

    st.subheader("Résultats de classification")

    columns = st.columns(len(results))

    for column, result in zip(columns, results):

        with column:

            st.markdown(
                "### Modèle " +
                result["model_version"].upper()
            )

            st.metric(
                "Catégorie prédite",
                result["category"],
            )

            st.metric(
                "Probabilité estimée",
                f'{result["probability"]:.2%}',
            )

            st.progress(result["probability"])

            st.caption(
                f'Marge : {result["margin"]:.2%}'
            )

    st.divider()

    st.subheader("Comparaison des modèles")

    comparison = pd.DataFrame([
        {
            "Modèle": result["model_version"].upper(),
            "Catégorie": result["category"],
            "Probabilité (%)": round(
                result["probability"] * 100, 2
            ),
            "Marge (%)": round(
                result["margin"] * 100, 2
            ),
        }
        for result in results
    ])

    st.dataframe(
        comparison,
        hide_index=True,
    )

    st.bar_chart(
        comparison.set_index("Modèle")[
            "Probabilité (%)"
        ]
    )

    st.subheader("Probabilités par catégorie")

    probabilities = pd.DataFrame({
        result["model_version"].upper(): {
            category: value * 100
            for category, value
            in result["probabilities"].items()
        }
        for result in results
    })

    st.bar_chart(probabilities, stack=False)

    st.warning(
        "Les probabilités ne sont pas calibrées et "
        "ne représentent pas une mesure d'exactitude. "
        "L'évaluation indépendante RSS reste à terminer."
    )
