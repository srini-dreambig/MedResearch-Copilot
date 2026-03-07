import React from 'react';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { useDashboard } from '@/contexts/DashboardContext';
import { Button } from '@/components/ui/button';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import {
  Microscope, MessageSquare, Search, BookOpen, GitBranch, LogOut, Plus, Sun, Moon,
  PanelLeftClose, PanelLeft, Network, TrendingUp, Activity, Download, FolderOpen
} from 'lucide-react';

const navItems = [
  { id: 'chat', label: 'Research Chat', icon: MessageSquare, path: '/dashboard' },
  { id: 'search', label: 'Semantic Search', icon: Search, path: '/dashboard/search' },
  { id: 'library', label: 'Paper Library', icon: BookOpen, path: '/dashboard/library' },
  { id: 'workspace', label: 'Workspace', icon: FolderOpen, path: '/dashboard/workspace' },
  { id: 'graph', label: 'Knowledge Graph', icon: Network, path: '/dashboard/graph' },
  { id: 'trends', label: 'Research Trends', icon: TrendingUp, path: '/dashboard/trends' },
  { id: 'alerts', label: 'Research Alerts', icon: Activity, path: '/dashboard/alerts' },
  { id: 'ingest', label: 'Data Ingestion', icon: Download, path: '/dashboard/ingest' }
];

const DashboardLayout = () => {
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const { sidebarCollapsed, setSidebarCollapsed, selectedProvider, setSelectedProvider,
    selectedModel, setSelectedModel, models } = useDashboard();
  const navigate = useNavigate();
  const location = useLocation();

  const activeTab = navItems.find(n => n.path === location.pathname)?.id || 'chat';

  const handleModelChange = (provider, model) => {
    setSelectedProvider(provider);
    setSelectedModel(model);
  };

  return (
    <TooltipProvider>
      <div className="flex h-screen bg-background" data-testid="dashboard">
        {/* Sidebar */}
        <aside className={`${sidebarCollapsed ? 'w-14' : 'w-48'} border-r border-border flex flex-col bg-card/50 transition-all duration-200`}>
          <div className="h-11 px-3 flex items-center gap-2 border-b border-border">
            <Microscope className="w-4 h-4 text-primary flex-shrink-0" />
            {!sidebarCollapsed && <span className="text-xs font-semibold truncate">MedResearch Copilot</span>}
          </div>

          <div className="p-1.5 flex items-center gap-1">
            <Button variant="ghost" size="icon" className="w-7 h-7 flex-shrink-0"
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)} data-testid="sidebar-toggle">
              {sidebarCollapsed ? <PanelLeft className="w-3.5 h-3.5" /> : <PanelLeftClose className="w-3.5 h-3.5" />}
            </Button>
            {!sidebarCollapsed && (
              <Button variant="outline" size="sm" className="flex-1 h-7 text-[10px] justify-start"
                onClick={() => navigate('/dashboard')} data-testid="new-chat-btn">
                <Plus className="w-3 h-3 mr-1" />New Chat
              </Button>
            )}
          </div>

          <nav className="flex-1 px-1.5 py-1 space-y-0.5 overflow-y-auto">
            {!sidebarCollapsed && (
              <div className="text-[9px] font-medium text-muted-foreground uppercase tracking-wider px-2 py-1">Features</div>
            )}
            {navItems.map((item) => (
              sidebarCollapsed ? (
                <Tooltip key={item.id}>
                  <TooltipTrigger asChild>
                    <button onClick={() => navigate(item.path)} data-testid={`nav-${item.id}`}
                      className={`w-full flex items-center justify-center p-2 rounded text-xs transition-colors ${
                        activeTab === item.id ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}>
                      <item.icon className="w-4 h-4" />
                    </button>
                  </TooltipTrigger>
                  <TooltipContent side="right">{item.label}</TooltipContent>
                </Tooltip>
              ) : (
                <button key={item.id} onClick={() => navigate(item.path)} data-testid={`nav-${item.id}`}
                  className={`w-full flex items-center gap-2 px-2 py-1.5 rounded text-[11px] transition-colors ${
                    activeTab === item.id ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:bg-muted hover:text-foreground'}`}>
                  <item.icon className="w-3.5 h-3.5 flex-shrink-0" />
                  <span className="truncate">{item.label}</span>
                </button>
              )
            ))}
          </nav>

          {/* User Section */}
          <div className="p-1.5 border-t border-border">
            {!sidebarCollapsed ? (
              <>
                <div className="flex items-center gap-2 px-2 py-1">
                  <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center text-[10px] font-medium text-primary flex-shrink-0">
                    {user?.name?.charAt(0) || 'U'}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="text-[10px] font-medium truncate">{user?.name}</div>
                    <div className="text-[9px] text-muted-foreground truncate">{user?.email}</div>
                  </div>
                </div>
                <div className="flex items-center gap-1 mt-1 px-2">
                  <Button variant="ghost" size="icon" className="w-6 h-6" onClick={toggleTheme} data-testid="theme-toggle-sidebar">
                    {theme === 'dark' ? <Sun className="w-3 h-3" /> : <Moon className="w-3 h-3" />}
                  </Button>
                  <Button variant="ghost" size="icon" className="w-6 h-6" onClick={logout} data-testid="logout-btn">
                    <LogOut className="w-3 h-3" />
                  </Button>
                </div>
              </>
            ) : (
              <div className="flex flex-col items-center gap-1">
                <Tooltip><TooltipTrigger asChild>
                  <div className="w-7 h-7 rounded-full bg-primary/20 flex items-center justify-center text-[10px] font-medium text-primary">
                    {user?.name?.charAt(0) || 'U'}
                  </div>
                </TooltipTrigger><TooltipContent side="right">{user?.name}</TooltipContent></Tooltip>
                <Tooltip><TooltipTrigger asChild>
                  <Button variant="ghost" size="icon" className="w-7 h-7" onClick={toggleTheme}>
                    {theme === 'dark' ? <Sun className="w-3 h-3" /> : <Moon className="w-3 h-3" />}
                  </Button>
                </TooltipTrigger><TooltipContent side="right">Toggle theme</TooltipContent></Tooltip>
                <Tooltip><TooltipTrigger asChild>
                  <Button variant="ghost" size="icon" className="w-7 h-7" onClick={logout}>
                    <LogOut className="w-3 h-3" />
                  </Button>
                </TooltipTrigger><TooltipContent side="right">Logout</TooltipContent></Tooltip>
              </div>
            )}
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 flex flex-col overflow-hidden">
          <header className="h-11 px-4 flex items-center justify-between border-b border-border bg-card/30">
            <h1 className="text-xs font-semibold text-foreground">
              {navItems.find(n => n.id === activeTab)?.label}
            </h1>
            <div className="flex items-center gap-2">
              <Select value={selectedProvider}
                onValueChange={(value) => { setSelectedProvider(value); setSelectedModel(models[value][0].value); }}>
                <SelectTrigger className="h-7 w-24 text-[10px]" data-testid="provider-select"><SelectValue /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="openai" className="text-[10px]">OpenAI</SelectItem>
                  <SelectItem value="anthropic" className="text-[10px]">Anthropic</SelectItem>
                  <SelectItem value="gemini" className="text-[10px]">Gemini</SelectItem>
                </SelectContent>
              </Select>
              <Select value={selectedModel} onValueChange={(value) => handleModelChange(selectedProvider, value)}>
                <SelectTrigger className="h-7 w-28 text-[10px]" data-testid="model-select"><SelectValue /></SelectTrigger>
                <SelectContent>
                  {models[selectedProvider]?.map((m) => (
                    <SelectItem key={m.value} value={m.value} className="text-[10px]">{m.label}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </header>
          <div className="flex-1 overflow-hidden">
            <Outlet />
          </div>
        </main>
      </div>
    </TooltipProvider>
  );
};

export default DashboardLayout;
