import React, { useState, useEffect } from 'react';
import styled from 'styled-components';
import { Toaster } from 'react-hot-toast';
import VoiceInterface from './components/VoiceInterface';
import LanguageSelector from './components/LanguageSelector';
import ConversationPanel from './components/ConversationPanel';
import StatusIndicator from './components/StatusIndicator';
import LiveTranscription from './components/LiveTranscription';
import { useVoiceAgent } from './utils/voiceAgent';

const AppContainer = styled.div`
  min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 20px;
  color: white;
`;

const Header = styled.header`
  text-align: center;
  margin-bottom: 40px;
`;

const Title = styled.h1`
  font-size: 3rem;
  font-weight: bold;
  margin-bottom: 10px;
  background: linear-gradient(45deg, #ffd700, #ffed4e);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
`;

const Subtitle = styled.p`
  font-size: 1.2rem;
  opacity: 0.9;
  margin-bottom: 20px;
`;

const MainContent = styled.main`
  display: grid;
  grid-template-columns: 1fr 2fr 1fr;
  gap: 30px;
  max-width: 1400px;
  width: 100%;
  
  @media (max-width: 768px) {
    grid-template-columns: 1fr;
    gap: 20px;
  }
`;

const LeftPanel = styled.div`
  display: flex;
  flex-direction: column;
  gap: 20px;
`;

const CenterPanel = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 30px;
`;

const RightPanel = styled.div`
  display: flex;
  flex-direction: column;
  gap: 20px;
`;

const LanguageDisplay = styled.div`
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border-radius: 15px;
  padding: 15px;
  text-align: center;
  border: 1px solid rgba(255, 255, 255, 0.2);
`;

const DetectedLanguage = styled.div`
  font-size: 0.9rem;
  opacity: 0.8;
  margin-bottom: 5px;
`;

const CurrentLanguage = styled.div`
  font-size: 1.1rem;
  font-weight: bold;
  color: #ffd700;
`;

function App() {
  const {
    isConnected,
    isListening,
    isProcessing,
    isPlayingAudio,
    currentLanguage,
    detectedLanguage,
    conversation,
    latestTranscript,
    liveTranscript,
    selectedLanguage,
    availableLanguages,
    conversationStarted,
    continuousMode,
    startListening,
    stopListening,
    stopAudio,
    sendTextMessage,
    startConversation,
    setSelectedLanguage,
    clearConversation
  } = useVoiceAgent();

  useEffect(() => {
    console.log('App mounted, voice agent initialized');
  }, []);

  return (
    <AppContainer>
      <Toaster 
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: 'rgba(0,0,0,0.8)',
            color: 'white',
          },
        }}
      />
      
      <Header>
        <Title>AI Voice Agent</Title>
        <Subtitle>
          Multilingual Voice Assistant with Hindi, Punjabi, Tamil, Bengali & English Support
        </Subtitle>
      </Header>

      <MainContent>
        <LeftPanel>
          <LanguageSelector
            selectedLanguage={selectedLanguage}
            availableLanguages={availableLanguages}
            onLanguageChange={setSelectedLanguage}
          />
          
          <LanguageDisplay>
            {detectedLanguage && (
              <DetectedLanguage>
                Detected: {availableLanguages.find(l => l.code === detectedLanguage)?.native || detectedLanguage}
              </DetectedLanguage>
            )}
            <CurrentLanguage>
              Current: {availableLanguages.find(l => l.code === currentLanguage)?.native || currentLanguage}
            </CurrentLanguage>
          </LanguageDisplay>
          
          <StatusIndicator 
            isConnected={isConnected}
            isListening={isListening}
            isProcessing={isProcessing}
          />
        </LeftPanel>

        <CenterPanel>
          <VoiceInterface
            isListening={isListening}
            isProcessing={isProcessing}
            isPlayingAudio={isPlayingAudio}
            onStartListening={startListening}
            onStopListening={stopListening}
            onStopAudio={stopAudio}
            onSendText={sendTextMessage}
            onStartConversation={startConversation}
            currentLanguage={currentLanguage}
            transcript={latestTranscript}
            conversationStarted={conversationStarted}
            continuousMode={continuousMode}
          />
          
          <LiveTranscription
            isListening={isListening}
            transcript={latestTranscript}
            liveTranscript={liveTranscript}
            currentLanguage={currentLanguage}
            availableLanguages={availableLanguages}
          />
        </CenterPanel>

        <RightPanel>
          <ConversationPanel
            conversation={conversation}
            onClearConversation={clearConversation}
            availableLanguages={availableLanguages}
          />
        </RightPanel>
      </MainContent>
    </AppContainer>
  );
}

export default App;