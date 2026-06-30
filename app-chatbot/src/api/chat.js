const API_BASE = import.meta.env.VITE_API_URL || '/api'

export async function checkHealth() {
  const res = await fetch(`${API_BASE}/health`)
  if (!res.ok) throw new Error('API injoignable')
  return res.json()
}

export async function streamChat(messages, { onChunk, onDone, onError }) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messages, stream: true }),
  })

  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `Erreur HTTP ${res.status}`)
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''

  while (true) {
    const { value, done } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const parts = buffer.split('\n\n')
    buffer = parts.pop() ?? ''

    for (const part of parts) {
      if (!part.startsWith('data: ')) continue
      try {
        const chunk = JSON.parse(part.slice(6))
        if (chunk.error) {
          onError?.(chunk.error)
          return
        }
        if (chunk.message?.content) {
          onChunk(chunk.message.content)
        }
        if (chunk.done) {
          onDone?.()
          return
        }
      } catch {
        // ignorer les lignes mal formées
      }
    }
  }

  onDone?.()
}
