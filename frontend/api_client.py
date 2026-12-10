"""Client HTTP partage par les fonctionnalites IA du frontend."""

import requests
import streamlit as st

from frontend.api_errors import format_api_error


def call_api(api_url, endpoint, payload):
    """Envoie une requete POST et traite les erreurs FastAPI."""

    try:
        response = requests.post(
            f"{api_url.rstrip('/')}/{endpoint}",
            json=payload,
            timeout=180,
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

    except requests.Timeout:

        st.error(
            "Le service IA met trop de temps a repondre : "
            "délai d’attente dépassé. "
            "Reessayez plus tard."
        )

        return None

    except requests.HTTPError as error:

        if error.response is None:

            st.error(
                "Service indisponible. Verifiez FastAPI."
            )

        else:

            st.error(
                format_api_error(
                    error,
                    "La requête FastAPI a échoué",
                )
            )

        return None

    except requests.RequestException as error:

        st.error(
            format_api_error(
                error,
                "La requête FastAPI a échoué",
            )
        )

        return None

    try:
        return response.json()

    except ValueError:

        st.error(
            "FastAPI a renvoyé une réponse JSON invalide."
        )

        return None
