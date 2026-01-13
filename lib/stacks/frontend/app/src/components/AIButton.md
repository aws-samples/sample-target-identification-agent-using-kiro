# AIButton Component

A reusable AI-themed gradient button component with sparkle icon.

## Features

- Purple-to-blue gradient background
- White sparkle/star icon
- Hover animations (lift and shadow)
- Loading state with spinning icon
- Multiple sizes (small, medium, large)
- Two variants (primary, secondary)
- Disabled state support

## Usage

```tsx
import { AIButton } from '../components/AIButton';

// Basic usage
<AIButton onClick={handleClick}>
  Create a new research
</AIButton>

// With size
<AIButton onClick={handleClick} size="large">
  Start Analysis
</AIButton>

// With loading state
<AIButton onClick={handleClick} loading={isLoading}>
  Processing...
</AIButton>

// With disabled state
<AIButton onClick={handleClick} disabled={!isValid}>
  Submit
</AIButton>

// Secondary variant
<AIButton onClick={handleClick} variant="secondary">
  Alternative Action
</AIButton>

// Small size
<AIButton onClick={handleClick} size="small">
  Quick Action
</AIButton>
```

## Props

| Prop | Type | Default | Description |
|------|------|---------|-------------|
| `onClick` | `() => void` | required | Click handler function |
| `children` | `React.ReactNode` | required | Button content (text) |
| `disabled` | `boolean` | `false` | Disables the button |
| `loading` | `boolean` | `false` | Shows loading spinner |
| `size` | `'small' \| 'medium' \| 'large'` | `'medium'` | Button size |
| `variant` | `'primary' \| 'secondary'` | `'primary'` | Color variant |

## Sizes

- **small**: 6px/16px padding, 12px font, 12px icon
- **medium**: 10px/24px padding, 14px font, 16px icon
- **large**: 14px/32px padding, 16px font, 20px icon

## Variants

- **primary**: Purple (#8B5CF6) to Blue (#3B82F6) gradient
- **secondary**: Indigo (#6366F1) to Purple (#8B5CF6) gradient

## Examples in Project

### Landing Page
```tsx
<AIButton onClick={() => setShowCreateModal(true)}>
  Create a new research
</AIButton>
```

### Research Page (Summarize)
```tsx
<AIButton 
  onClick={handleSummarize} 
  loading={isSummarizing}
  disabled={messages.length === 0}
>
  Summarize & Complete
</AIButton>
```

### With CloudScape Layout
```tsx
<Header
  actions={
    <AIButton onClick={handleAction}>
      AI Action
    </AIButton>
  }
>
  Page Title
</Header>
```

## Styling Notes

- Uses inline styles for maximum portability
- No external CSS dependencies
- Works with CloudScape Design System
- Gradient colors match AI/Gen-AI aesthetic
- Smooth transitions and hover effects
- Accessible with proper ARIA labels
