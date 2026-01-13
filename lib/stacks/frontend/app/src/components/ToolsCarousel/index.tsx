import { Box, Button } from '@cloudscape-design/components';

export interface Tool {
  id: string;
  name: string;
  icon: string;
  prompt: string;
}

interface ToolsCarouselProps {
  tools: Tool[];
  onSelectTool?: (tool: Tool) => void;
}

export const ToolsCarousel: React.FC<ToolsCarouselProps> = ({ tools, onSelectTool }) => {
  return (
    <Box padding={{ bottom: 'l' }}>
      <div className="tools-carousel" style={{
        display: 'flex',
        overflowX: 'auto',
        gap: '12px',
        paddingBottom: '12px'
      }}>
        {tools.map(tool => (
          <Button
            key={tool.id}
            variant="normal"
            onClick={() => onSelectTool?.(tool)}
            iconAlign="left"
          >
            {tool.name}
          </Button>
        ))}
      </div>
    </Box>
  );
};