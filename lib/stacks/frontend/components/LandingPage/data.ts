import { ResearchItem } from '../../../types';

export const ITEMS: ResearchItem[] = [
  {
    title: 'Mechanism of action for Herceptin',
    sequence: 'In progress',
    createDate: 'Sep 2, 2025',
    lastUpdateDate: 'Sep 3, 2025'
  },
  {
    title: 'FDA Adverse Event Reporting System study',
    sequence: 'Done',
    createDate: 'Sep 2, 2025',
    lastUpdateDate: 'Sep 3, 2025'
  },
  {
    title: 'BioGRID study',
    sequence: 'In progress',
    createDate: 'Sep 2, 2025',
    lastUpdateDate: 'Sep 3, 2025'
  },
  {
    title: 'Human Protein Atlas study',
    sequence: 'Done',
    createDate: 'Sep 2, 2025',
    lastUpdateDate: 'Sep 3, 2025'
  },
  {
    title: 'ZINC Database study',
    sequence: 'Done',
    createDate: 'Sep 2, 2025',
    lastUpdateDate: 'Sep 3, 2025'
  }
];

export const SUMMARY_STATS = {
  totalResearch: ITEMS.length,
  ongoing: ITEMS.filter(item => item.sequence === 'In progress').length,
  insights: 7,
  sentToWebLab: 4
};