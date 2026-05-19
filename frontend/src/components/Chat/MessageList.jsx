import React, { useEffect, useRef } from 'react';
import MarkdownMessage from './MarkdownMessage';

function MessageList({ messages, isTyping }) {
  const messagesEndRef = useRef(null);
  const messagesContainerRef = useRef(null);

  const scrollToBottom = () => {
    const container = messagesContainerRef.current;
    const isScrolledToBottom = container && 
      (container.scrollHeight - container.clientHeight <= container.scrollTop + 100);
    
    if (isScrolledToBottom) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  const renderTypingIndicator = () => (
    <div className="message mb-3">
      <div className="message-bubble fee bg-primary text-white d-inline-block p-3 rounded-3">
        <div className="message-header mb-2">
          <small className="text-white opacity-75">
            <i className="bi bi-robot me-1"></i>
            Fee
          </small>
        </div>
        <div className="typing-indicator">
          <span></span>
          <span></span>
          <span></span>
        </div>
      </div>
    </div>
  );

  if (messages.length === 0 && !isTyping) {
    return (
      <div className="text-center p-5">
        <i className="bi bi-chat-dots fs-1 text-muted mb-3 d-block"></i>
        <h5 className="text-muted fw-normal">Start a Conversation</h5>
        <p className="text-muted mb-0 small">Ask Fee about the document analysis</p>
      </div>
    );
  }

  return (
    <div className="messages-container p-3" ref={messagesContainerRef}>
      {messages.map((msg, index) => (
        <div
          key={msg.id || index}
          className={`message mb-3 ${msg.is_fee ? '' : 'text-end'}`}
        >
          <div 
            className={`message-bubble d-inline-block p-3 rounded-3 ${
              msg.is_fee 
                ? 'bg-primary text-white' 
                : 'bg-light border'
            }`}
          >
            <div className="message-header mb-2">
              <small className={msg.is_fee ? 'text-white opacity-75' : 'text-muted'}>
                {msg.is_fee ? (
                  <>
                    <i className="bi bi-robot me-1"></i>
                    Fee
                  </>
                ) : (
                  <>
                    <i className="bi bi-person me-1"></i>
                    You
                  </>
                )}
                <span className="ms-2">
                  {new Date(msg.timestamp).toLocaleTimeString([], { 
                    hour: '2-digit', 
                    minute: '2-digit'
                  })}
                </span>
              </small>
            </div>
            <div className="message-content">
              {msg.is_fee ? (
                <MarkdownMessage text={msg.message} />
              ) : (
                msg.message
              )}
            </div>
          </div>
        </div>
      ))}
      {isTyping && renderTypingIndicator()}
      <div ref={messagesEndRef} />
    </div>
  );
}

export default MessageList;