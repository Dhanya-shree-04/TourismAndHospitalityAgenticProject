export default function ChatMessage({ message, sender }) {
  const isAssistant = sender === 'assistant';

  return (
    <div className={`message-row ${sender}`}>
      <div className="message-avatar">{isAssistant ? 'AI' : 'You'}</div>
      <div className={`message-bubble ${sender}`}>
        {message}
      </div>
    </div>
  );
}
