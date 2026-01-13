import React from 'react';
import { Container, Header, BreadcrumbGroup, SpaceBetween } from '@cloudscape-design/components';
import { AIAssistant } from '../AIAssistant';
import { ToolsCarousel } from '../ToolsCarousel';

const tools = [
  { id: 'analyze', name: 'Analyze uploaded files', icon: 'file' },
  { id: 'drug-profile', name: 'Drug Profile Analysis', icon: 'drugs' },
  { id: 'risk-assessment', name: 'Patient Risk Assessment', icon: 'health' },
  { id: 'pathway-mapping', name: 'Molecular Pathway Mapping', icon: 'pathway' },
  { id: 'drug-design', name: 'Drug Design Hypothesis', icon: 'lab' }
];

export const NewResearch: React.FC = () => {
  const breadcrumbs = [
    { text: 'TargetID', href: '#/' },
    { text: 'AI powered research', href: '#/research' },
    { text: 'new conversation', href: '#' }
  ];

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
          />
          <ToolsCarousel tools={tools} />
        </SpaceBetween>
      </Container>
    </SpaceBetween>
  );
};