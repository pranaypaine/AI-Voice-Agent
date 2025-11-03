import React from 'react';
import styled, { keyframes } from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';

const pulseAnimation = keyframes`
  0%, 100% { opacity: 0.5; }
  50% { opacity: 1; }
`;

const TranscriptionContainer = styled(motion.div)`
  background: rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(10px);
  border-radius: 15px;
  padding: 20px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  min-height: 100px;
  max-width: 600px;
  width: 100%;
`;

const TranscriptionHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 15px;
  font-size: 0.9rem;
  opacity: 0.8;
`;

const LiveIndicator = styled.div`
  display: flex;
  align-items: center;
  gap: 5px;
  color: #ff6b6b;
  font-weight: 600;
`;

const PulseDot = styled.div`
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #ff6b6b;
  animation: ${pulseAnimation} 1.5s infinite;
`;

const TranscriptionText = styled.div`
  color: white;
  font-size: 1.1rem;
  line-height: 1.6;
  min-height: 60px;
`;

const PlaceholderText = styled.div`
  color: rgba(255, 255, 255, 0.5);
  font-style: italic;
`;

const LanguageTag = styled.span`
  background: rgba(255, 215, 0, 0.2);
  color: #ffd700;
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
`;

const LiveTranscription = ({ 
  isListening, 
  transcript,
  liveTranscript, 
  currentLanguage,
  availableLanguages 
}) => {
  const getLanguageName = () => {
    const lang = availableLanguages.find(l => l.code === currentLanguage);
    return lang ? lang.native : currentLanguage.toUpperCase();
  };

  // Show component if listening or if there's any transcript
  if (!isListening && !transcript && !liveTranscript) {
    return null;
  }

  // Use live transcript while listening, otherwise show final transcript
  const displayText = isListening && liveTranscript ? liveTranscript : transcript;

  return (
    <AnimatePresence>
      <TranscriptionContainer
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -20 }}
        transition={{ duration: 0.3 }}
      >
        <TranscriptionHeader>
          {isListening && (
            <LiveIndicator>
              <PulseDot />
              LIVE
            </LiveIndicator>
          )}
          <LanguageTag>{getLanguageName()}</LanguageTag>
        </TranscriptionHeader>
        
        <TranscriptionText>
          {displayText ? (
            displayText
          ) : (
            <PlaceholderText>
              {isListening ? 'Listening... Start speaking' : 'No transcription yet'}
            </PlaceholderText>
          )}
        </TranscriptionText>
      </TranscriptionContainer>
    </AnimatePresence>
  );
};

export default LiveTranscription;
