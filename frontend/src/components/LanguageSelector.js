import React, { useState } from 'react';
import styled from 'styled-components';
import { motion, AnimatePresence } from 'framer-motion';
import { FaGlobe, FaChevronDown } from 'react-icons/fa';

const SelectorContainer = styled.div`
  position: relative;
  width: 100%;
  max-width: 300px;
`;

const SelectorButton = styled(motion.button)`
  width: 100%;
  padding: 15px 20px;
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 15px;
  color: white;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 1rem;
  backdrop-filter: blur(10px);
  transition: all 0.3s ease;
  
  &:hover {
    background: rgba(255, 255, 255, 0.15);
    border-color: rgba(255, 255, 255, 0.3);
  }
`;

const LanguageInfo = styled.div`
  display: flex;
  align-items: center;
  gap: 12px;
`;

const LanguageIcon = styled(FaGlobe)`
  font-size: 1.2rem;
  color: #ffd700;
`;

const LanguageText = styled.div`
  display: flex;
  flex-direction: column;
  align-items: flex-start;
`;

const LanguageName = styled.div`
  font-weight: 500;
  font-size: 1rem;
`;

const LanguageNative = styled.div`
  font-size: 0.85rem;
  opacity: 0.8;
  color: #ffd700;
`;

const DropdownIcon = styled(motion.div)`
  display: flex;
  align-items: center;
  justify-content: center;
`;

const DropdownMenu = styled(motion.div)`
  position: absolute;
  top: 100%;
  left: 0;
  right: 0;
  background: rgba(0, 0, 0, 0.9);
  backdrop-filter: blur(15px);
  border: 1px solid rgba(255, 255, 255, 0.2);
  border-radius: 15px;
  overflow: hidden;
  z-index: 1000;
  margin-top: 8px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
`;

const LanguageOption = styled(motion.div)`
  padding: 15px 20px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 12px;
  transition: all 0.2s ease;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  
  &:last-child {
    border-bottom: none;
  }
  
  &:hover {
    background: rgba(255, 255, 255, 0.1);
  }
  
  ${props => props.isSelected && `
    background: rgba(255, 215, 0, 0.2);
    color: #ffd700;
  `}
`;

const OptionText = styled.div`
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  flex: 1;
`;

const OptionName = styled.div`
  font-weight: 500;
  font-size: 0.95rem;
`;

const OptionNative = styled.div`
  font-size: 0.8rem;
  opacity: 0.8;
`;

const AutoDetectBadge = styled.div`
  background: linear-gradient(45deg, #4834d4, #686de0);
  color: white;
  padding: 4px 8px;
  border-radius: 12px;
  font-size: 0.7rem;
  font-weight: 500;
  margin-left: auto;
`;

const LanguageSelector = ({ selectedLanguage, availableLanguages, onLanguageChange }) => {
  const [isOpen, setIsOpen] = useState(false);

  const selectedLangData = availableLanguages.find(lang => lang.code === selectedLanguage) || 
    availableLanguages.find(lang => lang.code === 'auto');

  const handleLanguageSelect = (langCode) => {
    onLanguageChange(langCode);
    setIsOpen(false);
  };

  return (
    <SelectorContainer>
      <SelectorButton
        onClick={() => setIsOpen(!isOpen)}
        whileTap={{ scale: 0.98 }}
      >
        <LanguageInfo>
          <LanguageIcon />
          <LanguageText>
            <LanguageName>
              {selectedLangData?.label || 'Select Language'}
            </LanguageName>
            {selectedLangData?.native && selectedLangData.native !== selectedLangData.label && (
              <LanguageNative>
                {selectedLangData.native}
              </LanguageNative>
            )}
          </LanguageText>
        </LanguageInfo>
        
        <DropdownIcon
          animate={{ rotate: isOpen ? 180 : 0 }}
          transition={{ duration: 0.3 }}
        >
          <FaChevronDown />
        </DropdownIcon>
      </SelectorButton>

      <AnimatePresence>
        {isOpen && (
          <DropdownMenu
            initial={{ opacity: 0, y: -10, scale: 0.95 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -10, scale: 0.95 }}
            transition={{ duration: 0.2 }}
          >
            {availableLanguages.map((language, index) => (
              <LanguageOption
                key={language.code}
                isSelected={language.code === selectedLanguage}
                onClick={() => handleLanguageSelect(language.code)}
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                whileHover={{ backgroundColor: 'rgba(255, 255, 255, 0.1)' }}
              >
                <OptionText>
                  <OptionName>{language.label}</OptionName>
                  {language.native && language.native !== language.label && (
                    <OptionNative>{language.native}</OptionNative>
                  )}
                </OptionText>
                
                {language.code === 'auto' && (
                  <AutoDetectBadge>
                    Auto
                  </AutoDetectBadge>
                )}
              </LanguageOption>
            ))}
          </DropdownMenu>
        )}
      </AnimatePresence>
    </SelectorContainer>
  );
};

export default LanguageSelector;