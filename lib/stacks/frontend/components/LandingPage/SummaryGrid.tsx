import { Box } from '@cloudscape-design/components';
import type { FC } from 'react';
import type { SummaryStats } from '../../types/research';

interface StatItemProps {
  label: string;
  value: number;
}

const StatItem: FC<StatItemProps> = ({ label, value }) => (
  <div>
    <Box variant="awsui-key-label">{label}</Box>
    <Box variant="awsui-value-large">{value}</Box>
  </div>
);

interface SummaryGridProps {
  stats: SummaryStats;
}

export const SummaryGrid: FC<SummaryGridProps> = ({ stats }) => {
  const { totalResearch, ongoing, completed } = stats;
  
  return (
    <>
      <StatItem label="Total Research" value={totalResearch} />
      <StatItem label="Ongoing" value={ongoing} />
      <StatItem label="Completed" value={completed} />
    </>
  );
};