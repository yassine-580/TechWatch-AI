import requests
import streamlit as st


OPERATION_LABELS = {
    "generate_text": "Generation de texte",
    "embed": "Embeddings"
}


def show_quota_dashboard(api_url):

    st.subheader("Consommation Gemini")

    try:

        response = requests.get(
            f"{api_url.rstrip('/')}/quota",
            timeout=10
        )

        response.raise_for_status()

        quota = response.json()

    except (requests.RequestException, ValueError):

        st.warning(
            "Impossible de recuperer les quotas Gemini."
        )

        return

    st.caption(
        f"Budget journalier : {quota['day']} (UTC)"
    )

    columns = st.columns(2)

    for column, operation in zip(
        columns,
        OPERATION_LABELS
    ):

        details = quota["operations"][operation]

        limit = details["limit"]
        used = details["used"]
        remaining = details["remaining"]

        percentage = (
            min(1.0, max(0.0, used / limit))
            if limit > 0
            else 0.0
        )

        with column:

            st.metric(
                OPERATION_LABELS[operation],
                f"{used}/{limit}"
            )

            st.progress(percentage)

            st.caption(
                f"{remaining} appels restants"
            )

            if remaining == 0:

                st.warning(
                    "Budget journalier epuise."
                )

    st.divider()

    col1, col2 = st.columns(2)

    col1.metric(
        "Delai de reprise",
        f"{quota['cooldown_minutes']} min"
    )

    col2.metric(
        "Blocages actifs",
        len(quota["blocked_operations"])
    )

    if quota["cooldown_active"]:

        st.warning(
            "Un blocage Gemini temporaire est actif."
        )

        for operation, until in (
            quota["blocked_operations"].items()
        ):

            label = OPERATION_LABELS.get(
                operation,
                operation
            )

            st.write(
                f"{label} : bloque jusqu'au {until}"
            )

    if quota["budget_exceeded"]:

        st.warning(
            "Le budget journalier Gemini est epuise."
        )

        for operation in (
            quota["budget_blocked_operations"]
        ):

            st.write(
                OPERATION_LABELS.get(
                    operation,
                    operation
                )
            )

    if quota["automatic_analysis_available"]:

        st.success(
            "Analyse automatique autorisee."
        )

    else:

        st.info(
            "Le prochain cycle automatique sera reporte."
        )

    st.caption(
        "Limites locales de TechWatch AI. "
        "Ces compteurs ne representent pas "
        "les quotas officiels de Google Gemini."
    )
