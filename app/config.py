
import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Config:

    app_mode: str
    chat_url: str
    confirm_url: str
    timeout: float
    schema_version: str = "1.0"
    query_url: str = ""
    analysis_url: str = ""


def cargar_configuracion():

    mode = os.getenv(
        "APP_MODE", "fixture"
    ).strip().lower()

    if mode not in ("fixture", "integrated"):
        raise ValueError(
            "APP_MODE debe ser fixture o integrated."
        )

    timeout = float(
        os.getenv("N8N_TIMEOUT", "120")
    )

    if not 0 < timeout <= 300:
        raise ValueError("Timeout fuera del rango permitido.")

    return Config(
        app_mode=mode,
        chat_url=os.getenv("N8N_CHAT_URL", ""),
        confirm_url=os.getenv("N8N_CONFIRM_URL", ""),
        timeout=timeout,
        query_url=os.getenv("N8N_QUERY_URL", ""),
        analysis_url=os.getenv("N8N_ANALYSIS_URL", "")
    )


CONFIG = cargar_configuracion()
