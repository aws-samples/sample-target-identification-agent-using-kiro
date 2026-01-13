import { SideNavigation } from '@cloudscape-design/components';

interface NavigationProps {
  activeHref?: string;
}

export const Navigation = ({ activeHref }: NavigationProps) => {
  return (
    <SideNavigation
      activeHref={activeHref}
      items={[
        { type: 'link', text: 'Home', href: '/' }
      ]}
    />
  );
};