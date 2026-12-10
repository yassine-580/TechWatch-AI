import requests
import streamlit as st


OPERATION_LABELS = {
    "generate_text": "Generation de texte",
    "embed": "Embeddings"
}


def _valid_count(value):
    return type(value) is int and value >= 0


def _valid_quota(quota):
    if not isinstance(quota, dict):
        return False

    if not isinstance(quota.get("day"), str):
        return False

    operations = quota.get("operations")

    if not isinstance(operations, dict):
        return False

    for operation in OPERATION_LABELS:
        details = operations.get(operation)

        if not isinstance(details, dict):
            return False

        if not all(
            _valid_count(details.get(key))
            for key in ("limit", "used", "remaining")
        ):
            return False

        if details["limit"] < 1:
            return False

        if details["remaining"] != max(
            0, details["limit"] - details["used"]
        ):
            return False

    if not _valid_count(quota.get("cooldown_minutes")):
        return False

    blocked = quota.get("blocked_operations")

    if not isinstance(blocked, dict):
        return False

    if not all(
        isinstance(key, str) and isinstance(value, str)
        for key, value in blocked.items()
    ):
        return False

    budget_blocked = quota.get("budget_blocked_operations")

    if not isinstance(budget_blocked, list):
        return False

    if not all(
        isinstance(item, str)
        for item in budget_blocked
    ):
        return False

    return all(
        type(quota.get(key)) is bool
        for key in (
            "cooldown_active",
            "budget_exceeded",
            "automatic_analysis_available",
        )
    )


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

    if not _valid_quota(quota):
        st.warning(
            "Donnees de quotas Gemini invalides ou incompletes."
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
            "Budget disponible pour l'analyse automatique."
        )

    else:

        st.info(
            "Analyse automatique temporairement indisponible en raison des limites Gemini."
        )

    st.caption(
        "Limites locales de TechWatch AI. "
        "Ces compteurs ne representent pas "
        "les quotas officiels de Google Gemini."
    )
