import React from 'react';
import styled, { keyframes, css } from 'styled-components';
import { motion } from 'framer-motion';
import { FaWifi, FaMicrophone, FaCog } from 'react-icons/fa';

const pulse = keyframes`
  0% { opacity: 1; }
  50% { opacity: 0.5; }
  100% { opacity: 1; }
`;

const StatusContainer = styled.div`
  background: rgba(255, 255, 255, 0.1);
  backdrop-filter: blur(10px);
  border-radius: 15px;
  padding: 20px;
  border: 1px solid rgba(255, 255, 255, 0.2);
  display: flex;
  flex-direction: column;
  gap: 15px;
`;

const StatusTitle = styled.h4`
  color: white;
  font-size: 1rem;
  font-weight: 600;
  margin: 0;
  text-align: center;
`;

const StatusItem = styled(motion.div)`
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 15px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
`;

const StatusIcon = styled.div`
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1rem;
  
  ${props => {
    if (props.status === 'active') {
      return css`
        color: #4ade80;
        animation: ${pulse} 2s infinite;
      `;
    } else if (props.status === 'inactive') {
      return css`color: #f87171;`;
    } else {
      return css`color: #fbbf24;`;
    }
  }}
`;

const StatusLabel = styled.div`
  flex: 1;
  color: white;
  font-size: 0.9rem;
  font-weight: 500;
`;

const StatusDot = styled.div`
  width: 8px;
  height: 8px;
  border-radius: 50%;
  
  ${props => {
    if (props.status === 'connected') {
      return `
        background: #4ade80;
        box-shadow: 0 0 10px #4ade80;
      `;
    } else if (props.status === 'disconnected') {
      return `background: #f87171;`;
    } else {
      return `background: #fbbf24;`;
    }
  }}
`;

const ConnectionQuality = styled.div`
  display: flex;
  gap: 2px;
  align-items: center;
`;

const QualityBar = styled.div`
  width: 3px;
  height: 12px;
  background: ${props => props.active ? '#4ade80' : 'rgba(255,255,255,0.3)'};
  border-radius: 1px;
  
  &:nth-child(1) { height: 8px; }
  &:nth-child(2) { height: 10px; }
  &:nth-child(3) { height: 12px; }
  &:nth-child(4) { height: 14px; }
`;

const ProcessingIndicator = styled.div`
  display: flex;
  gap: 3px;
  align-items: center;
`;

const ProcessingDot = styled(motion.div)`
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #fbbf24;
`;

const StatusIndicator = ({ isConnected, isListening, isProcessing }) => {
  const getConnectionStatus = () => {
    if (isConnected) return 'connected';
    return 'disconnected';
  };

  const getListeningStatus = () => {
    if (isListening) return 'active';
    return 'inactive';
  };

  const getProcessingStatus = () => {
    if (isProcessing) return 'active';
    return 'inactive';
  };

  const processingAnimation = {
    animate: {
      scale: [1, 1.2, 1],
      opacity: [0.5, 1, 0.5],
    },
    transition: {
      duration: 0.8,
      repeat: Infinity,
      ease: "easeInOut",
    }
  };

  return (
    <StatusContainer>
      <StatusTitle>System Status</StatusTitle>
      
      <StatusItem
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ delay: 0.1 }}
      >
        <StatusIcon status={getConnectionStatus()}>
          <FaWifi />
        </StatusIcon>
        <StatusLabel>Connection</StatusLabel>
        <StatusDot status={getConnectionStatus()} />
      </StatusItem>

      <StatusItem
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ delay: 0.2 }}
      >
        <StatusIcon status={getListeningStatus()}>
          <FaMicrophone />
        </StatusIcon>
        <StatusLabel>Microphone</StatusLabel>
        <ConnectionQuality>
          <QualityBar active={isListening} />
          <QualityBar active={isListening} />
          <QualityBar active={isListening} />
          <QualityBar active={isListening} />
        </ConnectionQuality>
      </StatusItem>

      <StatusItem
        initial={{ opacity: 0, x: -20 }}
        animate={{ opacity: 1, x: 0 }}
        transition={{ delay: 0.3 }}
      >
        <StatusIcon status={getProcessingStatus()}>
          <FaCog style={{ 
            transform: isProcessing ? 'rotate(0deg)' : 'none',
            animation: isProcessing ? 'spin 2s linear infinite' : 'none'
          }} />
        </StatusIcon>
        <StatusLabel>Processing</StatusLabel>
        
        {isProcessing ? (
          <ProcessingIndicator>
            {[0, 1, 2].map(i => (
              <ProcessingDot
                key={i}
                {...processingAnimation}
                transition={{
                  ...processingAnimation.transition,
                  delay: i * 0.2
                }}
              />
            ))}
          </ProcessingIndicator>
        ) : (
          <StatusDot status="inactive" />
        )}
      </StatusItem>
    </StatusContainer>
  );
};

export default StatusIndicator;