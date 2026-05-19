import React, { useState } from 'react';
import { sendChatMessage } from '../../services/api';

function MessageInput({ documentId, onMessageSent, onUserMessage, disabled, onSendStart, onSendEnd }) {
  const [message, setMessage] = useState('');
  const [error, setError] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!message.trim() || disabled) return;

    const currentMessage = message.trim();
    setMessage(''); // Clear input immediately

    // Create user message object
    const userMessage = {
      id: Date.now(), // Temporary ID
      message: currentMessage,
      is_fee: false,
      timestamp: new Date().toISOString()
    };
    
    // Immediately display user message
    onUserMessage(userMessage);
    
    try {
      setError(null);
      onSendStart?.();
      
      const response = await sendChatMessage(documentId, currentMessage);
      
      if (response.conversation && Array.isArray(response.conversation)) {
        // Only send Fee's response since we've already shown the user message
        const feeResponse = response.conversation.find(msg => msg.is_fee);
        if (feeResponse && onMessageSent) {
          onMessageSent([feeResponse]);
        }
      } else {
        throw new Error('Invalid response format');
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      setError(error.message || 'Failed to send message');
    } finally {
      onSendEnd?.();
    }
  };

  return (
    <div className="message-input-container border-top mt-auto">
      {error && (
        <div className="alert alert-danger alert-dismissible fade show m-2 py-2">
          <div className="d-flex align-items-center">
            <i className="bi bi-exclamation-circle me-2"></i>
            <span>{error}</span>
            <button 
              type="button" 
              className="btn-close ms-auto"
              onClick={() => setError(null)} 
              aria-label="Close"
            />
          </div>
        </div>
      )}
      
      <form onSubmit={handleSubmit} className="p-3">
        <div className="input-group">
          <input
            type="text"
            className="form-control"
            placeholder={disabled ? "Please wait for analysis to complete..." : "Ask Fee about this document..."}
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            disabled={disabled}
          />
          <button
            type="submit"
            className="btn btn-primary"
            disabled={disabled || !message.trim()}
          >
            <i className="bi bi-send me-2"></i>
            <span className="d-none d-sm-inline">Send</span>
          </button>
        </div>
      </form>
    </div>
  );
}

export default MessageInput;