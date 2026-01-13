import { Container, Header, BreadcrumbGroup, SpaceBetween } from '@cloudscape-design/components';
import { AIAssistant } from '../AIAssistant';
import { ToolsCarousel } from '../ToolsCarousel';
import { useState } from 'react';

import { Tool } from '../ToolsCarousel';

const tools: Tool[] = [
  { 
    id: 'analyze', 
    name: 'Analyze uploaded files', 
    icon: 'file',
    prompt: 'Please analyze the uploaded files for any important findings.'
  },
  { 
    id: 'drug-profile', 
    name: 'Drug Profile Analysis', 
    icon: 'drugs',
    prompt: 'Could you analyze the drug profile for [drug name] and provide key insights?'
  },
  { 
    id: 'risk-assessment', 
    name: 'Patient Risk Assessment', 
    icon: 'health',
    prompt: 'Please assess the patient risk factors based on the provided data.'
  },
  { 
    id: 'pathway-mapping', 
    name: 'Molecular Pathway Mapping', 
    icon: 'pathway',
    prompt: 'Can you map the molecular pathways involved in [disease/condition]?'
  },
  { 
    id: 'drug-design', 
    name: 'Drug Design Hypothesis', 
    icon: 'lab',
    prompt: 'Help me develop a drug design hypothesis for targeting [target/pathway].'
  }
];

export const NewResearch = () => {
  const [inputMessage, setInputMessage] = useState('');
  
  const breadcrumbs = [
    { text: 'TargetID', href: '/' },
    { text: 'AI powered research', href: '/research' },
    { text: 'new conversation', href: '' }
  ];

  const handleToolSelect = (tool: Tool) => {
    setInputMessage(tool.prompt);
  };

  return (
    <SpaceBetween size="l">
      <BreadcrumbGroup items={breadcrumbs} />
      <Header variant="h1">
        AI powered research - new conversation
      </Header>
      <Container>
        <SpaceBetween size="xxl">
          <AIAssistant
            title="AI Assistant for Healthcare Research"
            description="Accelerate your research work with our advanced assistant. Explore scientific papers, analyze data, and develop research hypotheses."
            defaultInput={inputMessage}
            onSendMessage={async (message) => {
              console.log('Message sent:', message);
              // TODO: Implement backend integration
            }}
          />
          <ToolsCarousel 
            tools={tools}
            onSelectTool={handleToolSelect}
          />
        </SpaceBetween>
      </Container>
      <style>{`
        .tools-carousel::-webkit-scrollbar {
          display: none;
        }
        .tools-carousel {
          -ms-overflow-style: none;
          scrollbar-width: none;
        }
      `}</style>
    </SpaceBetween>
  );
};