import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  PlayCircle,
  History,
  UserCircle,
  LogOut,
  Sparkles,
  Info,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { PRACTICE_TRACKS } from '../constants/practiceTracks';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/interview/setup', label: 'Custom Setup', icon: PlayCircle },
  { to: '/history', label: 'History', icon: History },
  { to: '/profile', label: 'Profile', icon: UserCircle },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const currentFull = `${location.pathname}${location.search}`;

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col md:flex-row">
      {/* Dark Navy Sidebar */}
      <aside className="w-full md:w-64 bg-slate-950 text-slate-100 flex flex-col shrink-0 border-b md:border-b-0 md:border-r border-slate-800">
        <div className="px-6 py-5 flex items-center gap-3 border-b border-slate-800/80">
          <div className="w-9 h-9 rounded-lg bg-indigo-600 flex items-center justify-center shadow-sm">
            <Sparkles className="w-5 h-5 text-white" />
          </div>
          <div>
            <span className="font-bold text-base tracking-tight text-white block leading-tight">
              InterviewPro AI
            </span>
            <span className="text-[11px] text-slate-400">Practice & Assessment</span>
          </div>
        </div>

        <nav className="flex md:flex-col gap-1 p-3 overflow-x-auto flex-1">
          {navItems.map(({ to, label, icon: Icon }) => {
            const isActive =
              to === '/interview/setup'
                ? location.pathname === '/interview/setup' && !location.search
                : location.pathname.startsWith(to);
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg text-sm font-medium transition-colors whitespace-nowrap ${
                  isActive
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-900 hover:text-white'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{label}</span>
              </Link>
            );
          })}

          <div className="hidden md:block pt-4 pb-1 px-3">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Practice Tracks
            </p>
          </div>

          {PRACTICE_TRACKS.map(({ to, title, sub, icon: Icon, sidebarAccent }) => {
            const isActive = currentFull === to;
            return (
              <Link
                key={to}
                to={to}
                className={`flex items-center gap-3 px-3.5 py-2.5 rounded-lg transition-colors whitespace-nowrap ${
                  isActive
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-slate-900 hover:text-white'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-white' : sidebarAccent}`} />
                <div className="min-w-0">
                  <span className="text-sm font-medium block leading-tight">{title}</span>
                  <span
                    className={`hidden md:block text-[11px] leading-tight mt-0.5 ${
                      isActive ? 'text-indigo-100' : 'text-slate-400'
                    }`}
                  >
                    {sub}
                  </span>
                </div>
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800/80 hidden md:block">
          <div className="mb-3 px-1">
            <p className="text-sm font-medium text-white truncate">{user?.name}</p>
            <p className="text-xs text-slate-400 truncate">
              {user?.profile?.target_role || 'Candidate'}
            </p>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-900 hover:text-white transition-colors cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <div className="bg-slate-900/5 border-b border-slate-200 px-4 sm:px-8 py-2.5 flex items-center justify-between gap-4">
          <p className="text-xs text-slate-600 flex items-center gap-2">
            <Info className="w-3.5 h-3.5 text-indigo-600 shrink-0" />
            <span>
              AI-generated scores and feedback are practice estimates based on a configured rubric, not formal hiring assessments.
            </span>
          </p>
          <button
            type="button"
            onClick={handleLogout}
            className="md:hidden text-xs font-medium text-slate-700 hover:text-indigo-600 whitespace-nowrap"
          >
            Sign out
          </button>
        </div>

        <main className="flex-1 p-4 sm:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
