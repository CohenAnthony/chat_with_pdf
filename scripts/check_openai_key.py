"""Teste si la clé OpenAI est fonctionnelle.

Usage : python scripts/check_openai_key.py
Lit OPENAI_API_KEY depuis l'environnement ou un fichier .env à la racine.
"""
import os
import sys
from pathlib import Path


def load_env() -> None:
    env = Path(__file__).resolve().parent.parent / ".env"
    if not env.exists():
        return
    for line in env.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def main() -> int:
    load_env()
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or key.startswith("sk-..."):
        print("❌ OPENAI_API_KEY absente ou non renseignée.")
        return 1
    try:
        from openai import OpenAI
    except ImportError:
        print("❌ Paquet 'openai' manquant : pip install openai")
        return 1
    try:
        client = OpenAI(api_key=key)
        model = os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini")
        client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "ping"}],
            max_tokens=1,
        )
        print(f"✅ Clé fonctionnelle (modèle {model} accessible).")
        return 0
    except Exception as e:
        print(f"❌ Clé invalide ou erreur API : {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
