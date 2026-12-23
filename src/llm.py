"""Conexión opcional con un modelo de lenguaje.

Por defecto el agente corre en modo prueba (reglas, sin internet ni claves).
Para usar un LLM real se definen estas variables de entorno (ver .env.example):

    LLM_PROVIDER=openai
    OPENAI_API_KEY=...
    LLM_MODEL=gpt-4o-mini          # opcional
    OPENAI_BASE_URL=...            # opcional, para servicios compatibles con la API de OpenAI

El LLM solo interpreta la pregunta y redacta la respuesta. Los números siempre
salen de las herramientas de herramientas.py.
"""

import os
import warnings

try:  # python-dotenv es opcional: permite poner las variables en un archivo .env
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


def modo_configurado() -> str:
    """Devuelve 'llm' si hay proveedor y clave configurados, si no 'prueba'."""
    proveedor = os.getenv("LLM_PROVIDER", "prueba").strip().lower()
    if proveedor == "openai":
        if os.getenv("OPENAI_API_KEY"):
            return "llm"
        warnings.warn("LLM_PROVIDER=openai pero falta OPENAI_API_KEY: se usa el modo prueba.")
    return "prueba"


def crear_llm():
    """Crea el modelo de chat. Solo se llama en modo 'llm'."""
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        model=os.getenv("LLM_MODEL", "gpt-4o-mini"),
        temperature=0,
        base_url=os.getenv("OPENAI_BASE_URL") or None,
    )
