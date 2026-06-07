# Documentation — Chat avec vos PDF (RAG sourcé et vérifiable)

> Application qui permet d'importer 1 à 3 PDF et de « discuter » avec eux : chaque réponse
> du modèle est **streamée** token par token et **citée** avec l'extrait source réel et cliquable.

---

## 1. Vue d'ensemble

L'application est un système **RAG** (Retrieval-Augmented Generation). L'idée centrale :
un LLM (ici GPT-4o-mini) **ne connaît pas** le contenu de vos PDF. Plutôt que de le
ré-entraîner, on lui **fournit dans le prompt** les passages pertinents extraits des documents,
récupérés via une recherche sémantique. Le modèle répond donc « ancré » sur des sources réelles,
ce qui réduit fortement les hallucinations et permet de **citer** précisément (fichier + page).

Trois briques tournent ensemble (orchestrées par Docker Compose) :


| Service  | Rôle                                  | Techno           | Port |
| -------- | ------------------------------------- | ---------------- | ---- |
| Frontend | Interface upload + chat               | Next.js / React  | 3000 |
| Backend  | API, ingestion, retrieval, appels LLM | FastAPI / Python | 8000 |
| Qdrant   | Base de données vectorielle           | Qdrant           | 6333 |


---

## 2. Structure du projet

```
pers_proj/
├── docker-compose.yml        Orchestration des 3 services
├── .env / .env.example       Secrets & config (OPENAI_API_KEY, modèles…)
│
├── backend/
│   ├── pyproject.toml        Dépendances Python (PEP 621)
│   └── app/
│       ├── main.py           Point d'entrée FastAPI + CORS + routes
│       ├── config.py         Settings typés (Pydantic), valeurs par défaut
│       ├── schemas.py        Contrats de données (Pydantic) entrée/sortie
│       ├── routers/          Couche HTTP : handlers fins, zéro logique métier
│       │   ├── upload.py     POST /upload   (réception PDF, validations)
│       │   ├── chat.py       POST /chat     (retrieval + streaming SSE)
│       │   └── suggest.py    POST /suggest  (questions de relance)
│       ├── services/         Logique métier (cœur du RAG)
│       │   ├── ingestion.py  Parsing PDF → chunks → embeddings → Qdrant
│       │   ├── chunking.py   Découpage token-aware par paragraphes
│       │   ├── vectorstore.py Accès Qdrant (collection, upsert, search)
│       │   ├── llm.py        Appels OpenAI (embeddings, complete, stream)
│       │   └── retrieval.py  Recherche top-k + construction du contexte
│       └── prompts/          Prompts versionnés (traités comme du code)
│           ├── system.py     Prompt système d'ancrage + format citations
│           └── suggest.py    Prompt des relances
│
├── frontend/
│   ├── package.json          Next.js 14, React 18, Tailwind
│   └── app/ components/ lib/ UI + client API typé + parseur SSE
│
└── eval/                     Mini-évaluation du RAG (questions + runner)
```

**Principe d'architecture clé : séparation en couches.**
`routers` (HTTP) → `services` (métier) → `vectorstore`/`llm` (infra externe). Un routeur ne
fait que valider et déléguer. Cela rend chaque morceau testable et remplaçable isolément
(ex : changer Qdrant pour Pinecone = ne toucher que `vectorstore.py`).

---

## 3. Le flux RAG, étape par étape

### A. Ingestion (à l'upload) — `services/ingestion.py`

```
PDF (bytes)
  → _read_pages()    extraction texte page par page (pypdf), validations
  → chunk_pages()    découpage en extraits, la PAGE est conservée
  → llm.embed()      chaque chunk → vecteur 1536d (par batch de 100)
  → vectorstore.upsert()  stockage dans Qdrant avec métadonnées
```

Chaque point stocké dans Qdrant contient le vecteur **et** un payload
`{doc_id, filename, page, text}`. C'est ce payload qui rend les citations **vérifiables** :
on affiche le vrai extrait stocké, pas une référence inventée par le modèle.

### B. Interrogation (au chat) — `routers/chat.py` + `services/retrieval.py`

```
Question utilisateur
  → llm.embed(question)        question → vecteur (même espace que les chunks)
  → vectorstore.search()       recherche des top-k=5 chunks les plus proches (cosinus),
                               filtrés sur les doc_ids de la session
  → build_context()            formate les extraits en blocs numérotés [1]..[5]
  → build_system()             injecte ces sources dans le prompt système
  → llm.stream_chat()          le LLM répond en streaming, en citant [n]
```

La réponse part vers le frontend en **SSE** (Server-Sent Events) : d'abord un évènement
`citations` (le panneau des sources), puis une série d'évènements `token` (le texte qui
s'affiche progressivement), enfin `done`. Le parseur SSE est dans `frontend/lib/api.ts`.

### C. Rendu des citations — `frontend/components/Message.tsx`

Le texte de la réponse est scindé sur le motif `[\d+]`. Chaque `[n]` devient un badge
cliquable qui affiche en popover l'extrait exact (`filename · page · texte`). C'est la
boucle de confiance : l'utilisateur vérifie la source en un clic.

---

## 4. Concepts LLM / RAG illustrés ici

- **Embeddings** : transformation d'un texte en vecteur numérique. Deux textes proches de
sens donnent des vecteurs proches. C'est ce qui permet la **recherche sémantique** (par
sens, pas par mots-clés). Modèle : `text-embedding-3-small` (1536 dimensions).
- **Chunking** : on ne peut pas (et ne veut pas) embedder un PDF entier d'un bloc. On le
découpe. Ici, découpage **par paragraphes** avec une fenêtre **token-aware** (~600 tokens,
~100 d'overlap) plutôt qu'une taille fixe de caractères. L'overlap évite de couper une
idée en deux entre deux chunks. Conserver la `page` permet la citation.
- **Vector store** : base spécialisée qui indexe des vecteurs et répond « donne-moi les k
plus proches » très vite (Qdrant, distance **cosinus**). Le filtre par `doc_id` garantit
qu'on ne cherche que dans les documents de la session courante.
- **Top-k retrieval** : on récupère les 5 meilleurs extraits. Trop peu → on manque du
contexte ; trop → on noie le modèle et on paie plus de tokens.
- **Grounding (ancrage) & anti-hallucination** : le prompt système impose de s'appuyer sur
les sources, d'utiliser le format `[n]`, et de répondre « je ne trouve pas cette
information » si l'info est absente. Voir `prompts/system.py`.
- **Température** : `0.1` pour le chat (réponses factuelles, déterministes) vs `0.4` pour
les suggestions (un peu de créativité). Plus la température est basse, moins le modèle
« invente ».
- **Streaming (SSE)** : améliore la perception de rapidité — l'utilisateur lit pendant que
le modèle génère, au lieu d'attendre la réponse complète.

---

## 5. Bonnes pratiques de dev IA présentes dans le code

1. **Prompts versionnés comme du code** (`prompts/`) : un prompt est un artefact critique ;
  le garder en Python permet de le relire, le diff et le tester comme le reste.
2. **Citations vérifiables** : on stocke le texte source et on l'affiche réellement → la
  confiance ne repose pas sur la parole du modèle.
3. **Fallback explicite** : « je ne trouve pas » plutôt qu'une réponse inventée.
4. **Configuration centralisée et typée** (`config.py` via Pydantic Settings) : tous les
  paramètres RAG (top_k, chunk_tokens, modèles) au même endroit, surchargeable par `.env`.
5. **Secrets hors du code** : `OPENAI_API_KEY` dans `.env` (non committé).
6. **Embeddings par batch** : tient un PDF de 50 pages sans tout charger d'un coup.
7. **Garde-fous d'entrée** : 1–3 PDF, ≤ 60 pages, type MIME vérifié, PDF scanné/vide rejeté
  proprement (HTTP 422/413/415).
8. **Évaluation** (`eval/`) : un jeu de questions avec comportement attendu (dont un cas
  hors-document devant déclencher le fallback). Indispensable pour ne pas régresser quand
   on touche un prompt ou un paramètre.

---

## 6. Justification des choix technologiques


| Choix                                | Pourquoi                                                                                                               | Alternatives & arbitrage                                                                                                        |
| ------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| **FastAPI**                          | Async natif (idéal pour streaming SSE et appels réseau LLM), validation Pydantic intégrée, OpenAPI auto (`/docs`).     | Flask (pas d'async/typage natif), Django (trop lourd pour une API).                                                             |
| **Pydantic**                         | Contrats de données typés et validés aux frontières → erreurs claires, sérialisation propre.                           | dataclasses (pas de validation), validation manuelle (fragile).                                                                 |
| **Qdrant (Docker local)**            | Open-source, performant, filtrage par métadonnées natif, **aucun compte externe** requis, run local.                   | Pinecone/Weaviate (SaaS, dépendance compte), pgvector (ok mais setup SQL en plus), FAISS (pas de filtrage/persistance simples). |
| **OpenAI `gpt-4o-mini`**             | Excellent rapport qualité/coût/latence pour du RAG, suffisant car le modèle n'a qu'à synthétiser des sources fournies. | GPT-4o (plus cher, gain marginal ici), modèle local (infra/latence).                                                            |
| `**text-embedding-3-small` (1536d)** | Bon rapport coût/qualité, managé, dimension raisonnable pour le stockage.                                              | `-large` (3072d, plus cher/lourd), embeddings open-source (à héberger).                                                         |
| **Next.js 14 (App Router)**          | React moderne, streaming-friendly, TypeScript de bout en bout avec le backend typé.                                    | Vite/CRA (moins intégré), SvelteVue (autre écosystème).                                                                         |
| **Tailwind (sans lib UI)**           | Rapide à styler, **offline-safe** au build, pas de dépendance externe lourde.                                          | shadcn/ui (migration triviale plus tard), CSS modules (plus verbeux).                                                           |
| **tiktoken**                         | Compte les tokens exactement comme le modèle → chunking token-aware fiable.                                            | Comptage par caractères/mots (approximatif).                                                                                    |
| **SSE (vs WebSocket)**               | Flux serveur→client unidirectionnel : SSE est plus simple et suffisant pour streamer des tokens.                       | WebSocket (bidirectionnel, surdimensionné ici).                                                                                 |
| **Docker Compose**                   | Démarrage en une commande, parité dev/prod, isole Qdrant.                                                              | Setup manuel (fragile, non reproductible).                                                                                      |


---

## 7. Limites assumées & évolutions

**Coupé volontairement (POC)** : authentification, OCR des PDF scannés (détecté et refusé
proprement), persistance des conversations (état en mémoire navigateur).

**Premier point de rupture à forte charge** : l'ingestion est **synchrone et bloquante**
(parsing + embeddings dans la requête HTTP) et Qdrant est en instance unique. Correctifs :
ingestion en arrière-plan (queue/worker), cache d'embeddings, rate-limiting, Qdrant scalé.

**Avec plus de temps** : reranking (cross-encoder) + retrieval hybride BM25, ingestion
asynchrone, highlight du passage dans le PDF rendu, historique multi-sessions, tests
(pytest + Playwright) et observabilité (latence retrieval/LLM).

---

## 8. Démarrage rapide

```bash
cp .env.example .env        # renseigner OPENAI_API_KEY=sk-...
docker compose up --build
```

- Interface : [http://localhost:3000](http://localhost:3000)
- API + docs interactives : [http://localhost:8000/docs](http://localhost:8000/docs)
- Qdrant : [http://localhost:6333](http://localhost:6333)

Évaluation : `python eval/run_eval.py <doc_id>`