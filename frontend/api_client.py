import requests
import streamlit as st


def call_api(api_url, endpoint, payload):

    try:

        response = requests.post(
            f"{api_url.rstrip('/')}/{endpoint}",
            json=payload,
            timeout=180
        )

        if response.status_code == 429:

            try:

                data = response.json()

                detail = (
                    data.get("detail", {})
                    if isinstance(data, dict)
                    else {}
                )

            except ValueError:

                detail = {}

            code = (
                detail.get("code")
                if isinstance(detail, dict)
                else None
            )

            if code == "GEMINI_BUDGET_EXCEEDED":

                st.warning(
                    "Budget journalier Gemini epuise. "
                    "Le budget local sera renouvele "
                    "a minuit UTC. "
                    "Consultez le tableau de bord."
                )

            elif code == "GEMINI_QUOTA_EXCEEDED":

                st.warning(
                    "Quota Google Gemini atteint. "
                    "Reessayez plus tard."
                )

            else:

                st.warning(
                    "Trop de requetes. "
                    "Reessayez plus tard."
                )

            return None

        response.raise_for_status()

        return response.json()

    except requests.Timeout:

        st.error(
            "Le service IA met trop de temps a repondre. "
            "Reessayez plus tard."
        )

        return None

    except (requests.RequestException, ValueError):

        st.error(
            "Service indisponible. Verifiez FastAPI."
        )

        return None
