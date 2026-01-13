import React from 'react';
import { Box, SpaceBetween, TextContent } from '@cloudscape-design/components';

interface AIAssistantProps {
  title: string;
  description: string;
}

export const AIAssistant: React.FC<AIAssistantProps> = ({ title, description }) => {
  return (
    <Box textAlign="center" padding="xxl">
      <SpaceBetween size="m">
        <div style={{ 
          width: '120px', 
          height: '120px', 
          margin: '0 auto',
          background: 'linear-gradient(135deg, #FF69B4 0%, #4169E1 100%)',
          borderRadius: '60px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}>
          <span style={{ fontSize: '40px' }}>🧬</span>
        </div>
        <TextContent>
          <h2>{title}</h2>
          <p>{description}</p>
        </TextContent>
      </SpaceBetween>
    </Box>
  );
};