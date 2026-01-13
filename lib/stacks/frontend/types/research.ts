export interface ResearchItem {
  title: string;
  sequence: 'In progress' | 'Done' | 'Completed';
  createDate: string;
  lastUpdateDate: string;
  status?: 'in_progress' | 'completed';
}

export type ResearchStatus = ResearchItem['sequence'];

export interface BreadcrumbItem {
  text: string;
  href: string;
}

export interface SummaryStats {
  totalResearch: number;
  ongoing: number;
  completed: number;
}