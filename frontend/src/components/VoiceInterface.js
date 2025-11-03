import React, { useState, useRef, useEffect } from 'react';
import styled, { keyframes, css } from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';
import { FaMicrophone, FaMicrophoneSlash, FaStop, FaPaperPlane } from 'react-icons/fa';

const pulseAnimation = keyframes`
  0% { transform: scale(1); opacity: 1; }
  50% { transform: scale(1.1); opacity: 0.8; }
  100% { transform: scale(1); opacity: 1; }
`;

const VoiceContainer = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 30px;
  padding: 40px;
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(15px);
  border-radius: 25px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
`;

const MicrophoneButton = styled(motion.button)`
  width: 120px;
  height: 120px;
  border-radius: 50%;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 3rem;
  color: white;
  background: ${props => {
    if (props.isListening) return 'linear-gradient(45deg, #ff6b6b, #ee5a24)';
    if (props.isProcessing) return 'linear-gradient(45deg, #feca57, #ff9ff3)';
    return 'linear-gradient(45deg, #4834d4, #686de0)';
  }};
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.2);
  transition: all 0.3s ease;
  
  ${props => props.isListening && css`
    animation: ${pulseAnimation} 1s infinite;
  `}
  
  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 12px 35px rgba(0, 0, 0, 0.3);
  }
  
  &:active {
    transform: translateY(0);
  }
`;

const StatusText = styled.div`
  font-size: 1.2rem;
  font-weight: 500;
  text-align: center;
  min-height: 30px;
  opacity: 0.9;
`;

const TranscriptArea = styled.div`
  background: rgba(255, 255, 255, 0.1);
  border-radius: 15px;
  padding: 20px;
  min-height: 80px;
  width: 100%;
  max-width: 500px;
  text-align: center;
  font-size: 1.1rem;
  line-height: 1.5;
  border: 1px solid rgba(255, 255, 255, 0.2);
`;

const TextInput = styled.div`
  display: flex;
  gap: 10px;
  width: 100%;
  max-width: 500px;
`;

const TextInputField = styled.input`
  flex: 1;
  padding: 15px;
  border-radius: 25px;
  border: 1px solid rgba(255, 255, 255, 0.3);
  background: rgba(255, 255, 255, 0.1);
  color: white;
  font-size: 1rem;
  backdrop-filter: blur(10px);
  
  &::placeholder {
    color: rgba(255, 255, 255, 0.7);
  }
  
  &:focus {
    outline: none;
    border-color: #ffd700;
    box-shadow: 0 0 20px rgba(255, 215, 0, 0.3);
  }
`;

const SendButton = styled(motion.button)`
  width: 50px;
  height: 50px;
  border-radius: 50%;
  border: none;
  background: linear-gradient(45deg, #4834d4, #686de0);
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.2rem;
  
  &:hover {
    transform: scale(1.05);
  }
  
  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`;

const StopAudioButton = styled(motion.button)`
  padding: 12px 24px;
  border-radius: 25px;
  border: none;
  background: linear-gradient(45deg, #ff6b6b, #ee5a24);
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1rem;
  font-weight: 600;
  box-shadow: 0 4px 15px rgba(255, 107, 107, 0.3);
  
  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(255, 107, 107, 0.4);
  }
  
  &:active {
    transform: translateY(0);
  }
`;

const AudioVisualizer = styled.div`
  display: flex;
  gap: 3px;
  align-items: center;
  height: 40px;
  margin-top: 20px;
`;

const VisualizerBar = styled(motion.div)`
  width: 4px;
  background: linear-gradient(to top, #ffd700, #ffed4e);
  border-radius: 2px;
`;

const VoiceInterface = ({ 
  isListening, 
  isProcessing,
  isPlayingAudio,
  onStartListening, 
  onStopListening,
  onStopAudio,
  onSendText,
  onStartConversation,
  currentLanguage,
  transcript,
  conversationStarted,
  continuousMode
}) => {
  const [textInput, setTextInput] = useState('');
  const [showTextInput, setShowTextInput] = useState(false);
  const textInputRef = useRef(null);

  const getStatusText = () => {
    if (isListening) return continuousMode ? '🎤 Listening... (Continuous Mode)' : 'Listening... Speak now';
    if (isProcessing) return 'Processing your request...';
    if (!conversationStarted) return 'Start a conversation to begin';
    return continuousMode ? 'Click to speak (Continuous Mode Active)' : 'Click to speak or type a message';
  };

  const getLanguagePlaceholder = () => {
    const placeholders = {
      hi: 'अपना सन्देश यहाँ लिखें...',
      pa: 'ਆਪਣਾ ਸੰਦੇਸ਼ ਇੱਥੇ ਲਿਖੋ...',
      ta: 'உங்கள் செய்தியை இங்கே தட்டச்சு செய்யுங்கள்...',
      bn: 'এখানে আপনার বার্তা টাইপ করুন...',
      en: 'Type your message here...',
      auto: 'Type your message here...'
    };
    return placeholders[currentLanguage] || placeholders.en;
  };

  const handleMicrophoneClick = () => {
    if (isListening) {
      onStopListening();
    } else if (!isProcessing) {
      onStartListening();
    }
  };

  const handleSendText = () => {
    if (textInput.trim()) {
      onSendText(textInput.trim());
      setTextInput('');
      setShowTextInput(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendText();
    }
  };

  const getMicrophoneIcon = () => {
    if (isListening) return <FaStop />;
    if (isProcessing) return <FaMicrophoneSlash />;
    return <FaMicrophone />;
  };

  // Generate visualizer bars
  const visualizerBars = Array.from({ length: 12 }, (_, i) => (
    <VisualizerBar
      key={i}
      animate={{
        height: isListening ? [10, 30, 15, 35, 20] : [5],
      }}
      transition={{
        duration: 0.8,
        repeat: isListening ? Infinity : 0,
        delay: i * 0.1,
        ease: "easeInOut"
      }}
    />
  ));

  useEffect(() => {
    if (showTextInput && textInputRef.current) {
      textInputRef.current.focus();
    }
  }, [showTextInput]);

  return (
    <VoiceContainer>
      {!conversationStarted ? (
        <motion.button
          onClick={onStartConversation}
          style={{
            padding: '20px 40px',
            fontSize: '1.3rem',
            fontWeight: 'bold',
            background: 'linear-gradient(45deg, #4834d4, #686de0)',
            border: 'none',
            borderRadius: '50px',
            color: 'white',
            cursor: 'pointer',
            boxShadow: '0 8px 25px rgba(0, 0, 0, 0.2)',
          }}
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
        >
          🎙️ Start Conversation
        </motion.button>
      ) : (
        <MicrophoneButton
          isListening={isListening}
          isProcessing={isProcessing}
          onClick={handleMicrophoneClick}
          disabled={isProcessing}
          whileTap={{ scale: 0.95 }}
          whileHover={{ scale: 1.05 }}
        >
          {getMicrophoneIcon()}
        </MicrophoneButton>
      )}

      <StatusText>{getStatusText()}</StatusText>

      {isPlayingAudio && (
        <motion.div
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          exit={{ opacity: 0, scale: 0.8 }}
        >
          <StopAudioButton
            onClick={onStopAudio}
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
          >
            <FaStop /> Stop Audio
          </StopAudioButton>
        </motion.div>
      )}

      {isListening && (
        <AudioVisualizer>
          {visualizerBars}
        </AudioVisualizer>
      )}

      <AnimatePresence>
        {transcript && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
          >
            <TranscriptArea>
              {transcript}
            </TranscriptArea>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence>
        {showTextInput ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={{ opacity: 0, scale: 0.8 }}
            style={{ width: '100%', maxWidth: '500px' }}
          >
            <TextInput>
              <TextInputField
                ref={textInputRef}
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder={getLanguagePlaceholder()}
              />
              <SendButton
                onClick={handleSendText}
                disabled={!textInput.trim()}
                whileTap={{ scale: 0.9 }}
              >
                <FaPaperPlane />
              </SendButton>
            </TextInput>
          </motion.div>
        ) : (
          <motion.button
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            onClick={() => setShowTextInput(true)}
            style={{
              background: 'transparent',
              border: '1px solid rgba(255,255,255,0.3)',
              color: 'white',
              padding: '10px 20px',
              borderRadius: '20px',
              cursor: 'pointer',
              fontSize: '0.9rem'
            }}
          >
            Or type a message
          </motion.button>
        )}
      </AnimatePresence>
    </VoiceContainer>
  );
};

export default VoiceInterface;