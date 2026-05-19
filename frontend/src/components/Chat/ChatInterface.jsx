// frontend\src\components\Chat\ChatInterface.jsx
import React, { useState, useEffect } from 'react';
import MessageList from './MessageList';
import MessageInput from './MessageInput';
import { getDocumentConversations } from '../../services/api';
import Loading from '../common/Loading';

function ChatInterface({ documentId, analysis, fullHeight }) {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [isExpanded, setIsExpanded] = useState(true);
  const [isTyping, setIsTyping] = useState(false);

  useEffect(() => {
    if (documentId) {
      loadConversations();
    }
  }, [documentId]);

  const loadConversations = async () => {
    try {
      setLoading(true);
      const response = await getDocumentConversations(documentId);
      setMessages(response);
    } catch (err) {
      setError('Failed to load conversation history');
    } finally {
      setLoading(false);
    }
  };

  const handleNewMessage = (newMessages) => {
    setMessages(prev => [...prev, ...newMessages]);
  };

  const handleUserMessage = (userMessage) => {
    setMessages(prev => [...prev, userMessage]);
  };

  const handleSendStart = () => {
    setIsTyping(true);
  };

  const handleSendEnd = () => {
    setIsTyping(false);
  };

  if (!documentId) {
    return (
      <div className="card border-0 shadow-sm h-100">
        <div className="card-body text-center py-5">
          <i className="bi bi-chat-dots fs-1 text-muted mb-3 d-block"></i>
          <h3 className="h5 mb-2">Select a Document to Start Chat</h3>
          <p className="text-muted mb-0">Choose a document to begin analyzing with Fee</p>
        </div>
      </div>
    );
  }

  return (
    <div className={`card border-0 shadow-sm ${fullHeight ? 'h-100' : ''}`}>
      <div className="card-header bg-primary d-flex justify-content-between align-items-center py-3">
        <div className="d-flex align-items-center">
          <i className="bi bi-chat-dots text-white me-2"></i>
          <h3 className="h5 mb-0 text-white">Chat with Fee</h3>
        </div>
        <div className="d-flex gap-2">
          <button 
            className="btn btn-sm btn-outline-light"
            onClick={loadConversations}
            title="Refresh conversation"
          >
            <i className="bi bi-arrow-clockwise"></i>
          </button>
          {!fullHeight && (
            <button
              className="btn btn-sm btn-outline-light"
              onClick={() => setIsExpanded(!isExpanded)}
              title={isExpanded ? "Collapse chat" : "Expand chat"}
            >
              <i className={`bi bi-chevron-${isExpanded ? 'up' : 'down'}`}></i>
            </button>
          )}
        </div>
      </div>
      
      <div className={`card-body p-0 ${isExpanded ? '' : 'd-none'}`}>
        <div className={`chat-container ${fullHeight ? 'chat-container-full' : ''}`}>
          {loading ? (
            <Loading message="Loading conversation..." />
          ) : error ? (
            <div className="alert alert-danger m-3">
              <div className="d-flex align-items-center">
                <i className="bi bi-exclamation-circle me-2"></i>
                <span>{error}</span>
                <button 
                  className="btn btn-sm btn-outline-danger ms-auto"
                  onClick={loadConversations}
                >
                  Retry
                </button>
              </div>
            </div>
          ) : (
            <>
              <MessageList 
                messages={messages} 
                isTyping={isTyping}
              />
              <MessageInput 
                documentId={documentId} 
                onMessageSent={handleNewMessage}
                onUserMessage={handleUserMessage}
                disabled={!analysis}
                onSendStart={handleSendStart}
                onSendEnd={handleSendEnd}
              />
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default ChatInterface;