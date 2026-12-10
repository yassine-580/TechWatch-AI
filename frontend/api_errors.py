import requests


def format_api_error(error: requests.RequestException, context: str) -> str:
    if isinstance(error, requests.Timeout):
        return f"{context} : délai d’attente dépassé."

    if isinstance(error, requests.ConnectionError):
        return f"{context} : FastAPI est injoignable."

    if isinstance(error, requests.HTTPError):
        response = error.response
        status_code = response.status_code if response is not None else None

        if status_code == 422:
            return f"{context} : données rejetées (HTTP 422)."
        if status_code == 503:
            return f"{context} : service indisponible (HTTP 503)."
        if status_code == 404:
            return f"{context} : route API introuvable (HTTP 404)."
        if status_code is not None:
            return f"{context} : erreur HTTP {status_code}."

    return f"{context} : erreur de communication avec FastAPI."
