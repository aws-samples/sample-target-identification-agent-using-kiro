import React from 'react';
import { Container, SpaceBetween, Button, Input } from '@cloudscape-design/components';
import './styles.css';

interface FixedChatInputProps {
  value: string;
  onChange: (value: string) => void;
  onSend: () => void;
  disabled?: boolean;
  placeholder?: string;
}

export const FixedChatInput: React.FC<FixedChatInputProps> = ({
  value,
  onChange,
  onSend,
  disabled = false,
  placeholder = 'Type your message...'
}) => {
  const handleKeyDown = (event: CustomEvent<{ key: string; shiftKey?: boolean }>) => {
    if (event.detail.key === 'Enter' && !event.detail.shiftKey) {
      event.preventDefault();
      onSend();
    }
  };

  return (
    <div className="fixed-chat-input">
      <Container>
        <SpaceBetween direction="horizontal" size="xs">
          <div style={{ flex: 1 }}>
            <Input
              type="text"
              value={value}
              onChange={({ detail }) => onChange(detail.value)}
              onKeyDown={handleKeyDown}
              placeholder={placeholder}
              disabled={disabled}
            />
          </div>
          <Button
            variant="primary"
            iconName="arrow-right"
            onClick={onSend}
            disabled={disabled || !value.trim()}
          >
            Send
          </Button>
        </SpaceBetween>
      </Container>
    </div>
  );
};
