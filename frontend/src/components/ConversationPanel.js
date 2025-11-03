import React from 'react';
import styled from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';
import { FaUser, FaRobot, FaTrash, FaVolumeUp } from 'react-icons/fa';

const PanelContainer = styled.div`
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(15px);
  border-radius: 20px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  height: 600px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
`;

const PanelHeader = styled.div`
  padding: 20px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.2);
  display: flex;
  align-items: center;
  justify-content: space-between;
`;

const HeaderTitle = styled.h3`
  color: white;
  font-size: 1.2rem;
  font-weight: 600;
  margin: 0;
`;

const ClearButton = styled(motion.button)`
  background: rgba(255, 99, 99, 0.2);
  border: 1px solid rgba(255, 99, 99, 0.3);
  color: #ff6b6b;
  padding: 8px 12px;
  border-radius: 20px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
  
  &:hover {
    background: rgba(255, 99, 99, 0.3);
  }
`;

const ConversationArea = styled.div`
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 15px;
  
  &::-webkit-scrollbar {
    width: 6px;
  }
  
  &::-webkit-scrollbar-track {
    background: rgba(255, 255, 255, 0.1);
    border-radius: 3px;
  }
  
  &::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.3);
    border-radius: 3px;
  }
`;

const Message = styled(motion.div)`
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 15px;
  border-radius: 15px;
  max-width: 90%;
  
  ${props => props.isUser ? `
    background: linear-gradient(135deg, #4834d4, #686de0);
    margin-left: auto;
    flex-direction: row-reverse;
  ` : `
    background: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.2);
  `}
`;

const MessageIcon = styled.div`
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  flex-shrink: 0;
  
  ${props => props.isUser ? `
    background: rgba(255, 255, 255, 0.2);
    color: white;
  ` : `
    background: linear-gradient(45deg, #ffd700, #ffed4e);
    color: #333;
  `}
`;

const MessageContent = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
`;

const MessageText = styled.div`
  color: white;
  font-size: 0.95rem;
  line-height: 1.4;
  word-wrap: break-word;
`;

const MessageMeta = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 0.75rem;
  opacity: 0.7;
`;

const MessageTime = styled.span`
  color: rgba(255, 255, 255, 0.7);
`;

const MessageLanguage = styled.span`
  background: rgba(255, 215, 0, 0.2);
  color: #ffd700;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 0.7rem;
`;

const AudioButton = styled(motion.button)`
  background: none;
  border: none;
  color: rgba(255, 255, 255, 0.7);
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  
  &:hover {
    color: #ffd700;
    background: rgba(255, 215, 0, 0.1);
  }
`;

const EmptyState = styled.div`
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 15px;
  opacity: 0.6;
  text-align: center;
  padding: 40px 20px;
`;

const EmptyIcon = styled(FaRobot)`
  font-size: 3rem;
  color: rgba(255, 255, 255, 0.5);
`;

const EmptyText = styled.div`
  color: rgba(255, 255, 255, 0.7);
  font-size: 1rem;
`;

const ConversationPanel = ({ conversation, onClearConversation, availableLanguages }) => {
  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-US', { 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const getLanguageName = (langCode) => {
    const lang = availableLanguages.find(l => l.code === langCode);
    return lang?.label || langCode;
  };

  const playAudio = async (audioData) => {
    try {
      if (audioData && audioData.trim()) {
        // Convert base64 to blob and play
        const audioBlob = new Blob([
          Uint8Array.from(atob(audioData), c => c.charCodeAt(0))
        ], { type: 'audio/wav' });
        
        const audioUrl = URL.createObjectURL(audioBlob);
        const audio = new Audio(audioUrl);
        
        audio.onended = () => {
          URL.revokeObjectURL(audioUrl);
        };
        
        await audio.play();
      }
    } catch (error) {
      console.error('Error playing audio:', error);
    }
  };

  return (
    <PanelContainer>
      <PanelHeader>
        <HeaderTitle>Conversation</HeaderTitle>
        {conversation.length > 0 && (
          <ClearButton
            onClick={onClearConversation}
            whileTap={{ scale: 0.95 }}
          >
            <FaTrash />
            Clear
          </ClearButton>
        )}
      </PanelHeader>

      <ConversationArea>
        <AnimatePresence>
          {conversation.length === 0 ? (
            <EmptyState>
              <EmptyIcon />
              <EmptyText>
                Start a conversation by speaking or typing a message
              </EmptyText>
            </EmptyState>
          ) : (
            conversation.map((message, index) => (
              <Message
                key={`${message.timestamp}-${index}`}
                isUser={message.type === 'user'}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -20 }}
                transition={{ delay: index * 0.1 }}
              >
                <MessageIcon isUser={message.type === 'user'}>
                  {message.type === 'user' ? <FaUser /> : <FaRobot />}
                </MessageIcon>
                
                <MessageContent>
                  <MessageText>
                    {message.content}
                  </MessageText>
                  
                  <MessageMeta>
                    <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                      <MessageTime>
                        {formatTime(message.timestamp)}
                      </MessageTime>
                      
                      {message.language && message.language !== 'auto' && (
                        <MessageLanguage>
                          {getLanguageName(message.language)}
                        </MessageLanguage>
                      )}
                    </div>
                    
                    {message.type === 'assistant' && message.audioData && (
                      <AudioButton
                        onClick={() => playAudio(message.audioData)}
                        whileTap={{ scale: 0.9 }}
                        title="Play audio response"
                      >
                        <FaVolumeUp />
                      </AudioButton>
                    )}
                  </MessageMeta>
                </MessageContent>
              </Message>
            ))
          )}
        </AnimatePresence>
      </ConversationArea>
    </PanelContainer>
  );
};

export default ConversationPanel;