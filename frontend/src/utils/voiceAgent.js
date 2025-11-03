import { useState, useEffect, useRef, useCallback } from 'react';
import { v4 as uuidv4 } from 'uuid';
import toast from 'react-hot-toast';

export const useVoiceAgent = () => {
  // Connection and Socket
  const [socket, setSocket] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [clientId] = useState(() => uuidv4());

  // Audio and Recording
  const [isListening, setIsListening] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isPlayingAudio, setIsPlayingAudio] = useState(false);
  const mediaRecorderRef = useRef(null);
  const audioStreamRef = useRef(null);
  const audioChunksRef = useRef([]);
  const audioPlayerRef = useRef(null);

  // Language and Detection
  const [selectedLanguage, setSelectedLanguage] = useState('auto');
  const [currentLanguage, setCurrentLanguage] = useState('en');
  const [detectedLanguage, setDetectedLanguage] = useState(null);
  const [availableLanguages, setAvailableLanguages] = useState([]);

  // Conversation
  const [conversation, setConversation] = useState([]);
  const [latestTranscript, setLatestTranscript] = useState('');
  const [liveTranscript, setLiveTranscript] = useState(''); // Real-time streaming transcript
  const [conversationStarted, setConversationStarted] = useState(false);
  const [continuousMode, setContinuousMode] = useState(false);

  // Initialize WebSocket connection
  useEffect(() => {
    const wsUrl = `ws://localhost:8000/ws/${clientId}`;
    const newSocket = new WebSocket(wsUrl);

    newSocket.onopen = () => {
      console.log('Connected to voice agent');
      setIsConnected(true);
      toast.success('Connected to AI Voice Agent');
    };

    newSocket.onclose = () => {
      console.log('Disconnected from voice agent');
      setIsConnected(false);
      setIsListening(false);
      setIsProcessing(false);
      toast.error('Disconnected from server');
    };

    newSocket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleSocketMessage(data);
    };

    newSocket.onerror = (error) => {
      console.error('WebSocket error:', error);
      toast.error('Connection error');
    };

    setSocket(newSocket);

    return () => {
      if (audioStreamRef.current) {
        audioStreamRef.current.getTracks().forEach(track => track.stop());
      }
      if (audioPlayerRef.current) {
        try {
          audioPlayerRef.current.pause();
          if (audioPlayerRef.current.src) {
            URL.revokeObjectURL(audioPlayerRef.current.src);
          }
        } catch (error) {
          console.error('Error cleaning up audio player:', error);
        }
        audioPlayerRef.current = null;
      }
      if (newSocket.readyState === WebSocket.OPEN) {
        newSocket.close();
      }
    };
  }, [clientId]);

  // Load available languages
  useEffect(() => {
    const loadLanguages = async () => {
      try {
        const response = await fetch('/languages');
        const data = await response.json();
        setAvailableLanguages(data.languages || []);
      } catch (error) {
        console.error('Failed to load languages:', error);
        // Fallback languages
        setAvailableLanguages([
          { code: 'auto', label: 'Auto Detect', native: 'Auto' },
          { code: 'en', label: 'English', native: 'English' },
          { code: 'hi', label: 'Hindi', native: 'हिन्दी' },
          { code: 'pa', label: 'Punjabi', native: 'ਪੰਜਾਬੀ' },
          { code: 'ta', label: 'Tamil', native: 'தமிழ்' },
          { code: 'bn', label: 'Bengali', native: 'বাংলা' },
        ]);
      }
    };

    loadLanguages();
  }, []);

  const playAudioResponse = useCallback((audioData) => {
    if (!audioData) return;

    try {
      const byteCharacters = atob(audioData);
      const byteNumbers = new Array(byteCharacters.length);

      for (let i = 0; i < byteCharacters.length; i += 1) {
        byteNumbers[i] = byteCharacters.charCodeAt(i);
      }

      const audioBlob = new Blob([new Uint8Array(byteNumbers)], { type: 'audio/wav' });
      const audioUrl = URL.createObjectURL(audioBlob);

      if (!audioPlayerRef.current) {
        audioPlayerRef.current = new Audio();
      } else {
        try {
          audioPlayerRef.current.pause();
          if (audioPlayerRef.current.src) {
            URL.revokeObjectURL(audioPlayerRef.current.src);
          }
        } catch (error) {
          console.warn('Error resetting previous audio stream:', error);
        }
      }

      audioPlayerRef.current.src = audioUrl;
      
      // Handle audio end for continuous mode
      audioPlayerRef.current.onended = () => {
        URL.revokeObjectURL(audioUrl);
        setIsPlayingAudio(false);
        
        // In continuous mode, automatically start listening after response
        if (continuousMode && conversationStarted) {
          setTimeout(() => {
            // Use navigator.mediaDevices to check if we can access mic
            navigator.mediaDevices.getUserMedia({ audio: true })
              .then(stream => {
                stream.getTracks().forEach(track => track.stop());
                // Trigger listening through a custom event or state
                window.dispatchEvent(new CustomEvent('auto-start-listening'));
              })
              .catch(err => console.warn('Auto-listen failed:', err));
          }, 1000);
        }
      };

      setIsPlayingAudio(true);
      audioPlayerRef.current.play().catch((error) => {
        console.error('Autoplay failed:', error);
        setIsPlayingAudio(false);
      });
    } catch (error) {
      console.error('Failed to play audio response:', error);
    }
  }, [continuousMode, conversationStarted]);

  // Add message to conversation
  const addMessage = useCallback((type, content, language) => {
    const message = {
      type,
      content,
      language,
      timestamp: new Date().toISOString()
    };

    setConversation(prev => [...prev, message]);
  }, []);

  // Update last assistant message with audio data
  const updateLastAssistantMessage = useCallback((update) => {
    setConversation(prev => {
      const updated = [...prev];
      const lastMessage = updated[updated.length - 1];
      
      if (lastMessage && lastMessage.type === 'assistant') {
        updated[updated.length - 1] = { ...lastMessage, ...update };
      }
      
      return updated;
    });
  }, []);

  // Handle WebSocket messages
  const handleSocketMessage = useCallback((data) => {
    console.log('Received message:', data);

    switch (data.type) {
      case 'status':
        console.log('Status:', data.message);
        break;

      case 'language_detected':
        setDetectedLanguage(data.language);
        setCurrentLanguage(data.language);
        toast.success(`Language detected: ${data.language.toUpperCase()}`);
        break;

      case 'transcript':
        setLatestTranscript(data.text);
        setLiveTranscript(''); // Clear live transcript when final transcript arrives
        addMessage('user', data.text, data.language);
        break;

      case 'live_transcript':
        // Real-time streaming transcription update
        setLiveTranscript(data.text);
        break;

      case 'response':
        setIsProcessing(false);
        addMessage('assistant', data.text, data.language);
        break;

      case 'audio_response':
        if (data.audio_data) {
          updateLastAssistantMessage({ audioData: data.audio_data });
          playAudioResponse(data.audio_data);
        }
        break;

      case 'error':
        setIsProcessing(false);
        setIsListening(false);
        toast.error(`Error: ${data.message}`);
        break;

      default:
        console.log('Unknown message type:', data.type);
    }
  }, [addMessage, playAudioResponse, updateLastAssistantMessage]);

  // Start listening for audio input
  const startListening = useCallback(async () => {
    if (!isConnected || !socket) {
      toast.error('Not connected to server');
      return;
    }

    try {
      setLatestTranscript('');
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 16000,
          channelCount: 1
        }
      });

      audioStreamRef.current = stream;
      audioChunksRef.current = [];

      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm;codecs=opus'
      });

      mediaRecorderRef.current = mediaRecorder;

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
          
          // Send audio chunk for real-time transcription
          sendAudioChunk(event.data);
        }
      };

      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { 
          type: 'audio/webm;codecs=opus' 
        });
        
        sendAudioData(audioBlob);
        setLiveTranscript(''); // Clear live transcript when stopping
      };

      mediaRecorder.start(500); // Collect data every 500ms for real-time updates
      setIsListening(true);
      setLiveTranscript(''); // Clear previous live transcript
      toast.success('Listening started');

    } catch (error) {
      console.error('Error starting audio recording:', error);
      toast.error('Failed to access microphone');
    }
  }, [isConnected, socket]);

  // Auto-start listening event listener for continuous mode
  useEffect(() => {
    const handleAutoStart = () => {
      if (continuousMode && conversationStarted && !isListening && !isProcessing) {
        startListening();
      }
    };

    window.addEventListener('auto-start-listening', handleAutoStart);
    
    return () => {
      window.removeEventListener('auto-start-listening', handleAutoStart);
    };
  }, [continuousMode, conversationStarted, isListening, isProcessing, startListening]);

  // Stop listening
  const stopListening = useCallback(() => {
    if (mediaRecorderRef.current && isListening) {
      mediaRecorderRef.current.stop();
      setIsListening(false);
      setIsProcessing(true);
      
      if (audioStreamRef.current) {
        audioStreamRef.current.getTracks().forEach(track => track.stop());
      }
      
      toast.success('Processing audio...');
    }
  }, [isListening]);

  // Stop audio playback
  const stopAudio = useCallback(() => {
    if (audioPlayerRef.current) {
      try {
        audioPlayerRef.current.pause();
        audioPlayerRef.current.currentTime = 0;
        if (audioPlayerRef.current.src) {
          URL.revokeObjectURL(audioPlayerRef.current.src);
          audioPlayerRef.current.src = '';
        }
        setIsPlayingAudio(false);
        toast.success('Audio stopped');
      } catch (error) {
        console.error('Error stopping audio:', error);
      }
    }
  }, []);

  // Send audio chunk for real-time transcription
  const sendAudioChunk = useCallback(async (audioBlob) => {
    if (!socket || !audioBlob || socket.readyState !== WebSocket.OPEN) return;

    try {
      const reader = new FileReader();
      reader.onload = () => {
        const arrayBuffer = reader.result;
        const base64Audio = btoa(
          new Uint8Array(arrayBuffer)
            .reduce((data, byte) => data + String.fromCharCode(byte), '')
        );

        const message = {
          type: 'audio_stream',
          audio_data: base64Audio,
          language: selectedLanguage,
          session_id: clientId
        };

        socket.send(JSON.stringify(message));
      };

      reader.readAsArrayBuffer(audioBlob);
    } catch (error) {
      console.error('Error sending audio chunk:', error);
    }
  }, [socket, selectedLanguage, clientId]);

  // Send audio data to server (final)
  const sendAudioData = useCallback(async (audioBlob) => {
    if (!socket || !audioBlob) return;

    try {
      const reader = new FileReader();
      reader.onload = () => {
        const arrayBuffer = reader.result;
        const base64Audio = btoa(
          new Uint8Array(arrayBuffer)
            .reduce((data, byte) => data + String.fromCharCode(byte), '')
        );

        const message = {
          type: 'audio',
          audio_data: base64Audio,
          language: selectedLanguage,
          session_id: clientId
        };

        if (socket && socket.readyState === WebSocket.OPEN) {
          socket.send(JSON.stringify(message));
        }
      };

      reader.readAsArrayBuffer(audioBlob);
    } catch (error) {
      console.error('Error sending audio:', error);
      toast.error('Failed to send audio data');
      setIsProcessing(false);
    }
  }, [socket, selectedLanguage, clientId]);

  // Send text message
  const sendTextMessage = useCallback((text) => {
    if (!socket || !text.trim()) return;

    const message = {
      type: 'text',
      text: text.trim(),
      language: selectedLanguage,
      session_id: clientId,
      generate_audio: true
    };

    addMessage('user', text.trim(), selectedLanguage);
    setIsProcessing(true);
    
    if (socket && socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(message));
      toast.success('Message sent');
    } else {
      toast.error('Not connected to server');
    }
  }, [socket, selectedLanguage, clientId, addMessage]);

  // Start conversation with greeting
  const startConversation = useCallback(() => {
    if (!socket || !isConnected) {
      toast.error('Not connected to server');
      return;
    }

    const message = {
      type: 'start_conversation',
      language: selectedLanguage === 'auto' ? 'en' : selectedLanguage,
      session_id: clientId
    };

    if (socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(message));
      setConversationStarted(true);
      setContinuousMode(true);
      toast.success('Starting conversation...');
    }
  }, [socket, isConnected, selectedLanguage, clientId]);

  // Clear conversation
  const clearConversation = useCallback(() => {
    setConversation([]);
    setDetectedLanguage(null);
    setLatestTranscript('');
    setConversationStarted(false);
    setContinuousMode(false);
    toast.success('Conversation cleared');
  }, []);

  // Request voice greeting for language preview
  const requestLanguageGreeting = useCallback((langCode) => {
    if (!socket || !isConnected || langCode === 'auto') {
      return;
    }

    const message = {
      type: 'language_greeting',
      language: langCode,
      session_id: clientId
    };

    if (socket.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(message));
    }
  }, [socket, isConnected, clientId]);

  // Update selected language
  const handleLanguageChange = useCallback((langCode) => {
    setSelectedLanguage(langCode);
    
    if (langCode !== 'auto') {
      setCurrentLanguage(langCode);
    }

    // Send language preference to server
    if (socket) {
      const message = {
        type: 'config',
        config_type: 'language_preference',
        language: langCode,
        session_id: clientId
      };

      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(JSON.stringify(message));
      }
    }

    const langName = availableLanguages.find(l => l.code === langCode)?.label || langCode;
    
    // Play voice greeting for the selected language (after a short delay)
    if (langCode !== 'auto') {
      toast.success(`🔊 ${langName} selected - Playing greeting...`, {
        duration: 2000,
        icon: '🎙️'
      });
      setTimeout(() => {
        requestLanguageGreeting(langCode);
      }, 300);
    } else {
      toast.success(`Language set to ${langName}`);
    }
  }, [socket, clientId, availableLanguages, requestLanguageGreeting]);

  return {
    // Connection state
    isConnected,
    socket,

    // Audio state
    isListening,
    isProcessing,
    isPlayingAudio,

    // Language state
    selectedLanguage,
    currentLanguage,
    detectedLanguage,
    availableLanguages,

    // Conversation state
    conversation,
    latestTranscript,
    liveTranscript,
    conversationStarted,
    continuousMode,

    // Actions
    startListening,
    stopListening,
    stopAudio,
    sendTextMessage,
    startConversation,
    clearConversation,
    setSelectedLanguage: handleLanguageChange,
    setContinuousMode,
  };
};