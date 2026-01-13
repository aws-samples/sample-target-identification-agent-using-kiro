import React from 'react';
import { Cards, Box, SpaceBetween } from '@cloudscape-design/components';

interface Tool {
  id: string;
  name: string;
  icon: string;
}

interface ToolsCarouselProps {
  tools: Tool[];
}

export const ToolsCarousel: React.FC<ToolsCarouselProps> = ({ tools }) => {
  return (
    <Box>
      <SpaceBetween size="l">
        <Cards
          cardDefinition={{
            header: item => item.name,
            sections: [
              {
                id: "icon",
                content: item => (
                  <Box textAlign="center" padding={{ vertical: 'l' }}>
                    <span style={{ fontSize: '32px' }}>
                      {getIconForTool(item.icon)}
                    </span>
                  </Box>
                )
              }
            ]
          }}
          items={tools}
          trackBy="id"
          cardsPerRow={[
            { cards: 1, minWidth: 0 },
            { cards: 2, minWidth: 500 },
            { cards: 3, minWidth: 800 },
            { cards: 5, minWidth: 1200 }
          ]}
        />
      </SpaceBetween>
    </Box>
  );
};

function getIconForTool(icon: string): string {
  const iconMap: { [key: string]: string } = {
    file: '📄',
    drugs: '💊',
    health: '🏥',
    pathway: '🧬',
    lab: '🔬'
  };
  
  return iconMap[icon] || '🔍';
}