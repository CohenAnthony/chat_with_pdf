"""Prompt pour générer des questions de relance pertinentes et ancrées."""

SUGGEST_SYSTEM = (
    "Tu proposes des questions de relance courtes qu'un utilisateur pourrait poser "
    "ensuite, en lien avec la conversation et les documents. "
    "Renvoie EXACTEMENT 3 questions, une par ligne, sans numérotation ni puce."
)


def build_user(question: str, answer: str) -> str:
    return f"Question posée:\n{question}\n\nRéponse donnée:\n{answer}\n\nPropose 3 relances."
