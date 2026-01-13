import { Box, Container, SpaceBetween, Button, Input, TextContent } from '@cloudscape-design/components';
import React, { useState } from 'react';

interface Message {
  type: 'user' | 'assistant';
  content: string;
}

interface AIAssistantProps {
  title: string;
  description: string;
  defaultInput?: string;
  onSendMessage?: (message: string) => void;
}

export const AIAssistant: React.FC<AIAssistantProps> = ({ 
  title, 
  description, 
  defaultInput = '',
  onSendMessage 
}) => {
  const [inputValue, setInputValue] = useState(defaultInput);
  const [messages, setMessages] = useState<Message[]>([]);

  // Update input value when defaultInput changes
  React.useEffect(() => {
    setInputValue(defaultInput);
  }, [defaultInput]);

  const handleSend = () => {
    if (inputValue.trim()) {
      const newMessage: Message = {
        type: 'user',
        content: inputValue
      };
      setMessages([...messages, newMessage]);
      onSendMessage?.(inputValue);
      setInputValue('');
    }
  };

  return (
    <Container>
      <SpaceBetween size="l">
        <Box textAlign="center" padding={{ vertical: "xxl" }}>
          <div style={{ 
            width: '120px', 
            height: '120px', 
            margin: '0 auto',
            background: 'linear-gradient(135deg, rgba(255, 192, 203, 0.2) 0%, rgba(65, 105, 225, 0.2) 100%)',
            borderRadius: '60px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            position: 'relative'
          }}>
            <div style={{
              width: '60px',
              height: '60px',
              background: 'rgb(72, 90, 255)',
              borderRadius: '30px',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              <span style={{ fontSize: '24px', color: 'white' }}>AI</span>
            </div>
          </div>
          <Box margin={{ top: "l" }}>
            <TextContent>
              <h2>{title}</h2>
              <p>{description}</p>
            </TextContent>
          </Box>
        </Box>
        
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          height: '400px',
          border: '2px solid #d1d5db',
          borderRadius: '8px',
          overflow: 'hidden'
        }}>
          <div style={{
            flex: 1,
            overflowY: 'auto',
            padding: '16px'
          }}>
            {messages.map((message, index) => (
              <div
                key={index}
                style={{
                  padding: '12px',
                  backgroundColor: message.type === 'user' ? '#f4f4f4' : undefined,
                  borderRadius: '4px',
                  marginBottom: '8px'
                }}
              >
                <TextContent>
                  <p>{message.content}</p>
                </TextContent>
              </div>
            ))}
          </div>
          
          <div style={{ 
            borderTop: '2px solid #d1d5db',
            padding: '12px'
          }}>
            <SpaceBetween direction="horizontal" size="xs">
              <div style={{ flex: 1 }}>
                <Input
                  value={inputValue}
                  onChange={({ detail }) => setInputValue(detail.value)}
                  onKeyUp={event => {
                    if (event.detail.key === 'Enter') {
                      handleSend();
                    }
                  }}
                  placeholder="Type your message here..."
                  type="text"
                />
              </div>
              <Button 
                variant="primary"
                onClick={handleSend}
                disabled={!inputValue.trim()}
              >
                Send
              </Button>
            </SpaceBetween>
          </div>
        </div>
      </SpaceBetween>
    </Container>
  );
};