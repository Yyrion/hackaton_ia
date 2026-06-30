# DEV WEB — TechCorp Chat API

FastAPI backend qui sert de proxy devant Ollama pour exposer le modèle `phi3-financial`
au front. Gère le streaming (SSE), le health-check Ollama, et la liste des modèles.

## Lancer en une commande

```bash
./run.sh
```

Le script crée un virtualenv, installe les deps, et démarre l'API sur `http://localhost:8000`.

Prérequis :
- Le serveur Ollama doit tourner (`ollama serve`) avec le modèle créé depuis
  `ollama_server/Modelfile` : `ollama create phi3-financial -f ../../ollama_server/Modelfile`.

## Configuration

Copier `.env.example` vers `.env` et ajuster :

| Variable          | Défaut                     | Rôle                                   |
|-------------------|----------------------------|----------------------------------------|
| `OLLAMA_URL`      | `http://localhost:11434`   | URL du serveur Ollama (équipe INFRA)   |
| `OLLAMA_MODEL`    | `phi3-financial`           | Modèle par défaut                      |
| `HOST` / `PORT`   | `0.0.0.0` / `8000`         | Bind de l'API                          |
| `CORS_ORIGINS`    | `*`                        | Origines autorisées (CSV)              |
| `REQUEST_TIMEOUT` | `120`                      | Timeout HTTP vers Ollama (secondes)    |
| `RELOAD`          | `false`                    | Hot reload uvicorn                     |

## Endpoints

### `GET /health`
État de l'API + ping Ollama.
```bash
curl http://localhost:8000/health
```

### `GET /models`
Liste les modèles disponibles côté Ollama.
```bash
curl http://localhost:8000/models
```

### `POST /chat`
Envoie un message. `stream=true` (défaut) renvoie du **SSE** ; `stream=false` renvoie une réponse JSON unique.

```bash
curl -N -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Explique-moi ce qu'\''est un ETF."}],
    "temperature": 0.7,
    "stream": true
  }'
```

Body :
```json
{
  "messages": [{"role": "user", "content": "…"}],
  "model": "phi3-financial",
  "stream": true,
  "temperature": 0.7,
  "top_p": 0.9,
  "num_predict": 512
}
```

## Consommer le stream depuis le front

```js
const res = await fetch("http://localhost:8000/chat", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ messages: [{ role: "user", content: prompt }] }),
});

const reader = res.body.getReader();
const decoder = new TextDecoder();
let buffer = "";

while (true) {
  const { value, done } = await reader.read();
  if (done) break;
  buffer += decoder.decode(value, { stream: true });
  for (const line of buffer.split("\n\n")) {
    if (!line.startsWith("data: ")) continue;
    const chunk = JSON.parse(line.slice(6));
    if (chunk.message?.content) appendToUI(chunk.message.content);
    if (chunk.done) return;
  }
  buffer = buffer.endsWith("\n\n") ? "" : buffer.split("\n\n").pop();
}
```

## Doc interactive

Une fois l'API lancée : `http://localhost:8000/docs` (Swagger UI).
