import MessageList from './MessageList'
import ChatInput from './ChatInput'

export default function ChatWindow({ messages, isLoading, onSend }) {
  return (
    <div className="chat-window">
      <MessageList messages={messages} />
      <ChatInput onSend={onSend} disabled={isLoading} />
    </div>
  )
}
