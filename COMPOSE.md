# Docker Compose — TechCorp Chat (Ollama + API + Frontend)

Lance toute la stack en une commande.

## Lancement

```bash
cp .env.example .env   # ajuster les ports si besoin
docker compose up --build
```

Premier lancement : Ollama télécharge `phi3.5` (~2.2 GB) puis builde `phi3-financial`. Compte 3-5 min selon la connexion.

Services exposés (ports par défaut) :

| Service   | URL host                   | Rôle                                  |
|-----------|----------------------------|---------------------------------------|
| Frontend  | http://localhost:5173      | UI chat React (nginx en prod)         |
| API       | http://localhost:8002      | FastAPI proxy (`/health`, `/chat`)    |
| Ollama    | http://localhost:11434     | Serveur d'inférence                   |

Le front appelle l'API via `/api/*` → nginx la proxifie sur `api:8000` (réseau Docker). Pas de souci CORS ni de port en dur.

## Commandes utiles

```bash
docker compose up -d --build    # détaché
docker compose logs -f api      # suivre les logs d'un service
docker compose ps               # état des services
docker compose down             # stopper (garde le volume ollama)
docker compose down -v          # stopper + nettoyer le volume (perd les modèles)
```

## Recréer ou changer de modèle

Modifier `ollama_server/Modelfile` puis :
```bash
docker compose up ollama-init   # rebuild juste le modèle
```

Pour utiliser un autre modèle (ex: `qwen2.5:3b`) :
```bash
docker compose exec ollama ollama pull qwen2.5:3b
OLLAMA_MODEL=qwen2.5:3b docker compose up api
```

## Architecture du compose

```
┌──────────────┐   /api/*    ┌──────────┐   http://ollama:11434   ┌─────────┐
│  frontend    │ ──────────▶ │   api    │ ──────────────────────▶ │ ollama  │
│ (nginx :80)  │             │ (:8000)  │                         │ (:11434)│
└──────────────┘             └──────────┘                         └─────────┘
       ▲                          ▲                                    ▲
   :5173                       :8002                               :11434
       │                          │                                    │
   navigateur                  curl/dev                          (debug direct)
```

- `ollama-init` est un conteneur one-shot qui crée le modèle puis sort (Exit 0).
- Le volume `ollama-data` persiste les modèles entre `docker compose down/up`.

## ⚠️ Perfs sur Mac

Dans Docker, Ollama tourne en **CPU only** (pas d'accès au GPU Metal). C'est OK pour valider la stack et la démo, mais pour itérer rapidement, l'install native d'Ollama (`brew install ollama`) reste 5-10× plus rapide. Tu peux désactiver le service `ollama` du compose et pointer l'API sur ton Ollama natif via `OLLAMA_URL=http://host.docker.internal:11434`.

## Si des ports sont déjà pris

Éditer `.env` :
```env
API_PORT=8003
FRONTEND_PORT=3000
```
puis relancer `docker compose up`.
