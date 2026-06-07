# Chat avec vos PDF — RAG sourcé et vérifiable

Importez 1 à 3 PDF et discutez avec eux. Réponses **streamées** token par token, chaque
affirmation **citée** avec un extrait source réel et cliquable.

Stack : **Next.js** (App Router, TypeScript) · **FastAPI** (Pydantic) · **OpenAI** (LLM +
embeddings) · **Qdrant** (base vectorielle).

## Démarrage en une commande

```bash
cp .env.example .env        # renseignez OPENAI_API_KEY
docker compose up --build
```

- Front : http://localhost:3000
- API : http://localhost:8000 (docs : `/docs`)

Les clés passent par `.env` (jamais committé, voir `.gitignore`).

## Architecture

```
backend/app
  routers/    upload.py · chat.py · suggest.py   (handlers fins, zéro logique métier)
  services/   ingestion · chunking · retrieval · vectorstore · llm
  prompts/    system.py · suggest.py             (prompts versionnés, traités comme du code)
  schemas.py  modèles Pydantic (typage strict)
frontend
  app/        layout · page (orchestration upload ↔ chat)
  components/ Uploader · Chat · Message (rendu citations + highlight)
  lib/api.ts  client typé + parseur SSE
eval/         questions test + comportement attendu + runner
```

Flux critique : **upload → parsing page par page → chunking → embeddings → Qdrant →
retrieval top-k → prompt ancré → réponse streamée + citations**.

### Décisions GenAI (à défendre en debrief)
- **Chunking** : par paragraphes avec fenêtre token-aware (~600 tokens, overlap ~100) plutôt
  qu'une taille fixe aveugle → préserve la cohérence sémantique et garde la **page** pour citer.
- **Embeddings** : `text-embedding-3-small` (1536d) — bon rapport coût/qualité, managé.
- **Vector store** : Qdrant local (Docker) — pas de compte externe, filtre par `doc_id` natif.
- **Retrieval** : top-k=5, métadonnées `{doc_id, filename, page, text}` → citation **vérifiable**
  (le panneau affiche le vrai extrait stocké, pas une référence fabriquée).
- **Prompt système** (`prompts/system.py`) : ancrage strict aux sources, format `[n]` imposé,
  fallback explicite « Je ne trouve pas cette information dans les documents fournis ».

### Fonctionnalité libre : mise en évidence du passage source + relances suggérées
Cliquer sur une citation `[n]` met en surbrillance et scrolle vers l'extrait exact → confiance
immédiate. Après chaque réponse, 3 questions de relance ancrées sont proposées → découvrabilité.
Choix assumé : haute valeur perçue, faible coût, défendable côté produit.

## Robustesse
- 1–3 PDF, ≤ 60 pages, PDF uniquement (validations explicites côté API).
- PDF scanné/vide → 422 « aucun texte extractible » (état d'erreur géré côté UI).
- Embeddings par batch → tient un PDF de 50 pages sans tout charger en mémoire.
- États traités : chargement, vide, erreur (upload et chat).

## Évaluation
`eval/eval_questions.json` (5 cas dont un hors-document attendu en « je ne sais pas »).
`python eval/run_eval.py <doc_id>` vérifie heuristiquement citations et fallback.

## Ce que j'ai coupé (et pourquoi)
- **Auth** : hors scope d'un POC, à déléguer (Clerk/Supabase) plutôt que maison.
- **OCR** des PDF scannés : on détecte et on refuse proprement plutôt qu'une demi-solution.
- **Persistance des conversations** : état en mémoire navigateur, suffisant pour la démo.
- **shadcn/ui** : Tailwind à la main pour rester offline-safe au build ; migration triviale.

## Avec une journée de plus (dans l'ordre)
1. **Reranking** (cross-encoder) + retrieval hybride BM25 pour la précision.
2. Ingestion **asynchrone** (queue/worker) → encaisser la charge concurrente.
3. Highlight du passage **dans le PDF rendu** (react-pdf) plutôt que dans un panneau.
4. Persistance + historique multi-sessions, indicateur de confiance par réponse.
5. Tests (pytest + Playwright) et observabilité (latence retrieval/LLM).

## Ce qui casse en premier à 100 utilisateurs simultanés
Ingestion synchrone et bloquante (parsing + embeddings dans la requête) et instance Qdrant
unique. Correctif : ingestion en arrière-plan, cache d'embeddings, rate-limit, Qdrant scalé.
