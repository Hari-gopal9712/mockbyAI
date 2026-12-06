import { Code2, GraduationCap, MessageSquare, Users } from 'lucide-react';

export const PRACTICE_TRACKS = [
  {
    to: '/interview/setup?preset=communication',
    title: 'Communication Drill',
    sub: 'Clarity & fluency',
    meta: '15 min • Clarity & fluency',
    icon: MessageSquare,
    sidebarAccent: 'text-sky-400',
    badgeClass: 'bg-sky-50 text-sky-600 border-sky-200',
  },
  {
    to: '/interview/setup?preset=hr',
    title: 'Fresher HR Round',
    sub: 'STAR & behavioral',
    meta: '15 min • STAR & behavioral',
    icon: Users,
    sidebarAccent: 'text-purple-400',
    badgeClass: 'bg-purple-50 text-purple-600 border-purple-200',
  },
  {
    to: '/interview/setup?preset=fresher',
    title: 'Campus Placement',
    sub: 'Projects & CS basics',
    meta: '30 min • Projects & CS basics',
    icon: GraduationCap,
    sidebarAccent: 'text-emerald-400',
    badgeClass: 'bg-emerald-50 text-emerald-600 border-emerald-200',
  },
  {
    to: '/interview/setup?preset=technical',
    title: 'Technical & Coding',
    sub: 'Code & concepts',
    meta: '30 min • Code & concepts',
    icon: Code2,
    sidebarAccent: 'text-indigo-400',
    badgeClass: 'bg-indigo-50 text-indigo-600 border-indigo-200',
  },
] as const;
