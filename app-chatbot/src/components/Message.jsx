export default function Message({ role, content }) {
  const isUser = role === 'user'

  return (
    <div className={`message ${isUser ? 'message--user' : 'message--assistant'}`}>
      <span className="message__role">{isUser ? 'Vous' : 'Assistant'}</span>
      <p className="message__content">{content || '…'}</p>
    </div>
  )
}
