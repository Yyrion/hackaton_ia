import { useState, useEffect, useCallback } from 'react'
import ChatWindow from './components/ChatWindow'
import { checkHealth, streamChat } from './api/chat'
import './App.css'

function App() {
  const [messages, setMessages] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [apiStatus, setApiStatus] = useState(null)

  useEffect(() => {
    checkHealth()
      .then((data) => {
        setApiStatus(
          data.status === 'ok' && data.ollama === 'connected' ? 'ok' : 'degraded',
        )
      })
      .catch(() => setApiStatus('error'))
  }, [])

  const handleSend = useCallback(
    async (content) => {
      const userMessage = { role: 'user', content }
      const history = [...messages, userMessage]

      setMessages([...history, { role: 'assistant', content: '' }])
      setIsLoading(true)

      let assistantContent = ''

      try {
        await streamChat(history, {
          onChunk: (chunk) => {
            assistantContent += chunk
            setMessages((prev) => {
              const updated = [...prev]
              updated[updated.length - 1] = {
                role: 'assistant',
                content: assistantContent,
              }
              return updated
            })
          },
          onDone: () => setIsLoading(false),
          onError: (err) => {
            setMessages((prev) => {
              const updated = [...prev]
              updated[updated.length - 1] = {
                role: 'assistant',
                content: `Erreur : ${err}`,
              }
              return updated
            })
            setIsLoading(false)
          },
        })
      } catch (err) {
        setMessages((prev) => {
          const updated = [...prev]
          updated[updated.length - 1] = {
            role: 'assistant',
            content: `Erreur : ${err.message}`,
          }
          return updated
        })
        setIsLoading(false)
      }
    },
    [messages],
  )

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header__title">
          <h1>TechCorp Chat</h1>
          <span className="app-header__subtitle">Phi-3.5 Financial</span>
        </div>
        {apiStatus === 'degraded' && (
          <p className="status-banner status-banner--warning">
            API connectée, mais Ollama est injoignable.
          </p>
        )}
        {apiStatus === 'error' && (
          <p className="status-banner status-banner--error">
            Impossible de joindre l&apos;API (port 8000).
          </p>
        )}
      </header>
      <ChatWindow messages={messages} isLoading={isLoading} onSend={handleSend} />
    </div>
  )
}

export default App
