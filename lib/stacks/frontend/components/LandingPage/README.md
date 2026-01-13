# Landing Page Component

This component is built using AWS Cloudscape Design System components.

## Setup

1. Install dependencies:
```bash
npm install @cloudscape-design/components @cloudscape-design/collection-hooks
```

2. Add the following to your project's tsconfig.json:
```json
{
  "compilerOptions": {
    "jsx": "react",
    "esModuleInterop": true,
    "allowSyntheticDefaultImports": true
  }
}
```

3. Import and use the component:
```typescript
import { LandingPage } from './components/LandingPage';

// Use in your app
<LandingPage />
```

## Structure

- `index.tsx` - Main component file
- `types.ts` - TypeScript interfaces
- `data.ts` - Mock data
- `constants.ts` - Constant values
- `columnDefinitions.tsx` - Table column definitions
- `styles.css` - Custom styles

## Dependencies

- React 18+
- @cloudscape-design/components
- @cloudscape-design/collection-hooks