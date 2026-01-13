import React from 'react';
import { TableProps, Link, Box } from '@cloudscape-design/components';
import type { ResearchItem } from '../../../types';

export const COLUMN_DEFINITIONS: TableProps.ColumnDefinition<ResearchItem>[] = [
  {
    id: 'title',
    header: 'Research title',
    cell: item => <Link href="#">{item.title}</Link>,
    sortingField: 'title'
  },
  {
    id: 'sequence',
    header: 'Sequence',
    cell: item => (
      <Box color={item.sequence === 'Done' ? 'text-status-success' : 'text-status-info'}>
        {item.sequence}
      </Box>
    ),
    sortingField: 'sequence'
  },
  {
    id: 'createDate',
    header: 'Create date',
    cell: item => item.createDate,
    sortingField: 'createDate'
  },
  {
    id: 'lastUpdateDate',
    header: 'Last update date',
    cell: item => item.lastUpdateDate,
    sortingField: 'lastUpdateDate'
  }
];