import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import {
  Microscope,
  MessageSquare,
  Search,
  BookOpen,
  GitBranch,
  LogOut,
  Send,
  Plus,
  Sun,
  Moon,
  ChevronRight,
  ExternalLink,
  Bookmark,
  Loader2,
  Database,
  FileText,
  Trash2,
  Download,
  TrendingUp,
  BarChart3,
  Flame,
  Activity,
  ArrowUpRight,
  Clock,
  PanelLeftClose,
  PanelLeft,
  Network,
  LineChart
} from 'lucide-react';
import KnowledgeGraphViz from '@/components/KnowledgeGraphViz';
import { 
  EntityBarChart, 
  TimelineChart, 
  SourcePieChart, 
  EntityTypeChart,
  TrendingLineChart,
  RelationshipChart 
} from '@/components/TrendCharts';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = () => {
  const { user, logout, updatePreferences } = useAuth();
  const { theme, toggleTheme } = useTheme();
  
  // Sidebar state
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  
  // State
  const [activeTab, setActiveTab] = useState('chat');
  const [chatInput, setChatInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [chatSessions, setChatSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [loading, setLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [selectedModel, setSelectedModel] = useState(user?.preferred_model || 'gpt-5.2');
  const [selectedProvider, setSelectedProvider] = useState(user?.preferred_provider || 'openai');
  
  // Search state
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);
  
  // Papers state
  const [papers, setPapers] = useState([]);
  const [savedPapers, setSavedPapers] = useState([]);
  const [papersLoading, setPapersLoading] = useState(false);
  
  // Graph state
  const [graphEntity, setGraphEntity] = useState('');
  const [graphData, setGraphData] = useState(null);
  const [graphStats, setGraphStats] = useState(null);
  const [graphLoading, setGraphLoading] = useState(false);
  
  // Ingest state
  const [ingestQuery, setIngestQuery] = useState('');
  const [ingestSource, setIngestSource] = useState('pubmed');
  const [ingestLoading, setIngestLoading] = useState(false);
  const [ingestResult, setIngestResult] = useState(null);
  const [ingestAllLoading, setIngestAllLoading] = useState(false);
  const [ingestAllResult, setIngestAllResult] = useState(null);
  const [pipelineStatus, setPipelineStatus] = useState(null);
  
  // Trends state
  const [trendsOverview, setTrendsOverview] = useState(null);
  const [emergingResearch, setEmergingResearch] = useState(null);
  const [trendsLoading, setTrendsLoading] = useState(false);
  const [selectedTrendType, setSelectedTrendType] = useState('drugs');
  
  // Alerts state
  const [alerts, setAlerts] = useState([]);
  const [alertsLoading, setAlertsLoading] = useState(false);
  const [newAlertName, setNewAlertName] = useState('');
  const [newAlertQuery, setNewAlertQuery] = useState('');
  const [unreadCount, setUnreadCount] = useState(0);
  
  const messagesEndRef = useRef(null);

  const models = {
    openai: [
      { value: 'gpt-5.2', label: 'GPT-5.2' },
      { value: 'gpt-4o', label: 'GPT-4o' },
      { value: 'gpt-4o-mini', label: 'GPT-4o Mini' }
    ],
    anthropic: [
      { value: 'claude-sonnet-4.5', label: 'Claude Sonnet 4.5' },
      { value: 'claude-haiku-4.5', label: 'Claude Haiku 4.5' }
    ],
    gemini: [
      { value: 'gemini-3-flash', label: 'Gemini 3 Flash' },
      { value: 'gemini-3-pro', label: 'Gemini 3 Pro' }
    ]
  };

  const navItems = [
    { id: 'chat', icon: MessageSquare, label: 'Research Chat' },
    { id: 'search', icon: Search, label: 'Semantic Search' },
    { id: 'library', icon: BookOpen, label: 'Paper Library' },
    { id: 'graph', icon: GitBranch, label: 'Knowledge Graph' },
    { id: 'trends', icon: TrendingUp, label: 'Research Trends' },
    { id: 'alerts', icon: Activity, label: 'Research Alerts' },
    { id: 'ingest', icon: Database, label: 'Ingest Papers' }
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingContent]);

  useEffect(() => {
    if (user) {
      setSelectedModel(user.preferred_model || 'gpt-5.2');
      setSelectedProvider(user.preferred_provider || 'openai');
    }
  }, [user]);

  // Load chat sessions
  const loadChatSessions = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/chat/sessions`, { withCredentials: true });
      setChatSessions(response.data.sessions || []);
    } catch (error) {
      console.error('Load sessions error:', error);
    }
  }, []);

  // Load saved papers
  const loadSavedPapers = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/papers/saved/list`, { withCredentials: true });
      setSavedPapers(response.data.papers || []);
    } catch (error) {
      console.error('Load saved papers error:', error);
    }
  }, []);

  // Load graph stats
  const loadGraphStats = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/graph/stats`, { withCredentials: true });
      setGraphStats(response.data);
    } catch (error) {
      console.error('Load graph stats error:', error);
    }
  }, []);

  // Load trends overview
  const loadTrendsOverview = useCallback(async () => {
    setTrendsLoading(true);
    try {
      const [overviewRes, emergingRes] = await Promise.all([
        axios.get(`${API}/trends/overview`, { withCredentials: true }),
        axios.get(`${API}/trends/emerging`, { withCredentials: true })
      ]);
      setTrendsOverview(overviewRes.data);
      setEmergingResearch(emergingRes.data);
    } catch (error) {
      console.error('Load trends error:', error);
    } finally {
      setTrendsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadChatSessions();
    loadSavedPapers();
    loadGraphStats();
  }, [loadChatSessions, loadSavedPapers, loadGraphStats]);

  // Create new chat session
  const createNewSession = () => {
    const newSessionId = `session_${Date.now()}`;
    setCurrentSessionId(newSessionId);
    setMessages([]);
  };

  // Load chat history
  const loadChatHistory = async (sessionId) => {
    try {
      const response = await axios.get(`${API}/chat/history/${sessionId}`, { withCredentials: true });
      setMessages(response.data.messages || []);
      setCurrentSessionId(sessionId);
    } catch (error) {
      console.error('Load history error:', error);
    }
  };

  // Send chat message with streaming
  const sendMessage = async () => {
    if (!chatInput.trim() || loading) return;

    const sessionId = currentSessionId || `session_${Date.now()}`;
    if (!currentSessionId) setCurrentSessionId(sessionId);

    const userMessage = {
      role: 'user',
      content: chatInput,
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMessage]);
    const messageText = chatInput;
    setChatInput('');
    setLoading(true);
    setStreamingContent('');

    let citations = [];
    let fullContent = '';

    try {
      const response = await fetch(`${API}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({
          message: messageText,
          session_id: sessionId,
          model: selectedModel,
          provider: selectedProvider
        })
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value);
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              
              if (data.type === 'citations') {
                citations = data.data;
              } else if (data.type === 'content') {
                fullContent += data.data;
                setStreamingContent(prev => prev + data.data);
              } else if (data.type === 'done') {
                const assistantMessage = {
                  role: 'assistant',
                  content: fullContent,
                  citations: citations,
                  model_used: data.model_used,
                  created_at: new Date().toISOString()
                };
                setMessages(prev => [...prev, assistantMessage]);
                setStreamingContent('');
                loadChatSessions();
              } else if (data.type === 'error') {
                setMessages(prev => [...prev, {
                  role: 'assistant',
                  content: `Error: ${data.data}`,
                  created_at: new Date().toISOString()
                }]);
                setStreamingContent('');
              }
            } catch (e) {
              // Ignore parsing errors
            }
          }
        }
      }
    } catch (error) {
      console.error('Chat error:', error);
      try {
        const response = await axios.post(`${API}/chat/message`, {
          message: messageText,
          session_id: sessionId,
          model: selectedModel,
          provider: selectedProvider
        }, { withCredentials: true });

        const assistantMessage = {
          role: 'assistant',
          content: response.data.response,
          citations: response.data.citations,
          model_used: response.data.model_used,
          created_at: new Date().toISOString()
        };
        setMessages(prev => [...prev, assistantMessage]);
        loadChatSessions();
      } catch (fallbackError) {
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: 'Sorry, an error occurred. Please try again.',
          created_at: new Date().toISOString()
        }]);
      }
    } finally {
      setLoading(false);
      setStreamingContent('');
    }
  };

  // Semantic search
  const performSearch = async () => {
    if (!searchQuery.trim()) return;
    setSearchLoading(true);
    try {
      const response = await axios.post(`${API}/search/semantic`, {
        query: searchQuery,
        max_results: 20
      }, { withCredentials: true });
      setSearchResults(response.data.papers || []);
    } catch (error) {
      console.error('Search error:', error);
    } finally {
      setSearchLoading(false);
    }
  };

  // Load papers
  const loadPapers = async () => {
    setPapersLoading(true);
    try {
      const response = await axios.get(`${API}/papers`, { withCredentials: true });
      setPapers(response.data.papers || []);
    } catch (error) {
      console.error('Load papers error:', error);
    } finally {
      setPapersLoading(false);
    }
  };

  // Save paper
  const savePaper = async (paperId) => {
    try {
      await axios.post(`${API}/papers/save`, { paper_id: paperId }, { withCredentials: true });
      loadSavedPapers();
    } catch (error) {
      console.error('Save paper error:', error);
    }
  };

  // Query knowledge graph
  const queryGraph = async () => {
    if (!graphEntity.trim()) return;
    setGraphLoading(true);
    try {
      const response = await axios.post(`${API}/graph/query`, {
        entity_name: graphEntity
      }, { withCredentials: true });
      setGraphData(response.data);
    } catch (error) {
      console.error('Graph query error:', error);
    } finally {
      setGraphLoading(false);
    }
  };

  // Ingest papers
  const ingestPapers = async () => {
    if (!ingestQuery.trim()) return;
    setIngestLoading(true);
    setIngestResult(null);
    try {
      const response = await axios.post(`${API}/papers/ingest`, {
        query: ingestQuery,
        source: ingestSource,
        max_results: 50
      }, { withCredentials: true });
      setIngestResult(response.data);
      await axios.post(`${API}/papers/embed`, {}, { withCredentials: true });
      loadPapers();
      loadGraphStats();
      loadTrendsOverview();
    } catch (error) {
      console.error('Ingest error:', error);
      setIngestResult({ error: 'Failed to ingest papers' });
    } finally {
      setIngestLoading(false);
    }
  };

  // Ingest all sources (5-layer pipeline - background)
  const ingestAllSources = async () => {
    setIngestAllLoading(true);
    setIngestAllResult(null);
    try {
      await axios.post(`${API}/pipeline/ingest-all`, {}, { withCredentials: true });
      // Start polling for status
      pollPipelineStatus();
    } catch (error) {
      console.error('Ingest all error:', error);
      setIngestAllResult({ message: 'Failed to start pipeline' });
      setIngestAllLoading(false);
    }
  };

  // Poll pipeline status
  const pollPipelineStatus = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/pipeline/status`, { withCredentials: true });
      const status = response.data;
      setPipelineStatus(status);
      
      if (status.running) {
        setTimeout(pollPipelineStatus, 3000);
      } else {
        setIngestAllLoading(false);
        setIngestAllResult({
          message: status.error || `Pipeline complete: ${status.total_ingested} papers ingested`,
          results: status.results,
          total_ingested: status.total_ingested,
          total_found: status.total_found
        });
        loadGraphStats();
      }
    } catch (error) {
      console.error('Pipeline status error:', error);
      setIngestAllLoading(false);
    }
  }, [loadGraphStats]);

  // Load alerts
  const loadAlerts = useCallback(async () => {
    setAlertsLoading(true);
    try {
      const [alertsRes, unreadRes] = await Promise.all([
        axios.get(`${API}/alerts`, { withCredentials: true }),
        axios.get(`${API}/alerts/matches/unread`, { withCredentials: true })
      ]);
      setAlerts(alertsRes.data.alerts || []);
      setUnreadCount(unreadRes.data.unread_count || 0);
    } catch (error) {
      console.error('Load alerts error:', error);
    } finally {
      setAlertsLoading(false);
    }
  }, []);

  // Create alert
  const createAlert = async () => {
    if (!newAlertName.trim() || !newAlertQuery.trim()) return;
    try {
      await axios.post(`${API}/alerts/create`, {
        name: newAlertName,
        query: newAlertQuery,
        sources: ['pubmed', 'pmc', 'biorxiv', 'medrxiv'],
        frequency: 'daily'
      }, { withCredentials: true });
      setNewAlertName('');
      setNewAlertQuery('');
      loadAlerts();
    } catch (error) {
      console.error('Create alert error:', error);
    }
  };

  // Run alert
  const runAlert = async (alertId) => {
    try {
      const response = await axios.post(`${API}/alerts/${alertId}/run`, {}, { withCredentials: true });
      loadAlerts();
      return response.data;
    } catch (error) {
      console.error('Run alert error:', error);
    }
  };

  // Toggle alert
  const toggleAlert = async (alertId) => {
    try {
      await axios.post(`${API}/alerts/${alertId}/toggle`, {}, { withCredentials: true });
      loadAlerts();
    } catch (error) {
      console.error('Toggle alert error:', error);
    }
  };

  // Delete alert
  const deleteAlert = async (alertId) => {
    try {
      await axios.delete(`${API}/alerts/${alertId}`, { withCredentials: true });
      loadAlerts();
    } catch (error) {
      console.error('Delete alert error:', error);
    }
  };

  // Update model preferences
  const handleModelChange = async (provider, model) => {
    setSelectedProvider(provider);
    setSelectedModel(model);
    try {
      await updatePreferences({ preferred_provider: provider, preferred_model: model });
    } catch (error) {
      console.error('Update preferences error:', error);
    }
  };

  // Delete chat session
  const deleteSession = async (sessionId) => {
    try {
      await axios.delete(`${API}/chat/session/${sessionId}`, { withCredentials: true });
      loadChatSessions();
      if (currentSessionId === sessionId) {
        createNewSession();
      }
    } catch (error) {
      console.error('Delete session error:', error);
    }
  };

  // Handle nav click
  const handleNavClick = (id) => {
    setActiveTab(id);
    if (id === 'library') loadPapers();
    if (id === 'trends') loadTrendsOverview();
    if (id === 'alerts') loadAlerts();
  };

  // Entity type colors
  const getEntityColor = (type) => {
    const colors = {
      drugs: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30',
      diseases: 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30',
      genes: 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30',
      biomarkers: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30',
      outcomes: 'bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/30'
    };
    return colors[type] || 'bg-gray-500/10 text-gray-600 border-gray-500/30';
  };

  return (
    <TooltipProvider>
      <div className="flex h-screen bg-background" data-testid="dashboard">
        {/* Sidebar */}
        <aside className={`${sidebarCollapsed ? 'w-14' : 'w-48'} border-r border-border flex flex-col bg-card/50 transition-all duration-200`}>
          {/* Logo */}
          <div className="h-11 px-3 flex items-center gap-2 border-b border-border">
            <Microscope className="w-4 h-4 text-primary flex-shrink-0" />
            {!sidebarCollapsed && <span className="text-xs font-semibold truncate">MedResearch Copilot</span>}
          </div>

          {/* Toggle & New Chat */}
          <div className="p-1.5 flex items-center gap-1">
            <Button
              variant="ghost"
              size="icon"
              className="w-7 h-7 flex-shrink-0"
              onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
              data-testid="sidebar-toggle"
            >
              {sidebarCollapsed ? <PanelLeft className="w-3.5 h-3.5" /> : <PanelLeftClose className="w-3.5 h-3.5" />}
            </Button>
            {!sidebarCollapsed && (
              <Button
                variant="outline"
                size="sm"
                className="flex-1 h-7 text-[10px] justify-start"
                onClick={createNewSession}
                data-testid="new-chat-btn"
              >
                <Plus className="w-3 h-3 mr-1" />
                New Chat
              </Button>
            )}
            {sidebarCollapsed && (
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    variant="outline"
                    size="icon"
                    className="w-7 h-7"
                    onClick={createNewSession}
                  >
                    <Plus className="w-3 h-3" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent side="right">New Chat</TooltipContent>
              </Tooltip>
            )}
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-1.5 py-1 space-y-0.5 overflow-y-auto">
            {!sidebarCollapsed && (
              <div className="text-[9px] font-medium text-muted-foreground uppercase tracking-wider px-2 py-1">
                Features
              </div>
            )}
            {navItems.map((item) => (
              sidebarCollapsed ? (
                <Tooltip key={item.id}>
                  <TooltipTrigger asChild>
                    <button
                      onClick={() => handleNavClick(item.id)}
                      className={`w-full flex items-center justify-center p-2 rounded text-xs transition-colors ${
                        activeTab === item.id
                          ? 'bg-primary/10 text-primary'
                          : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                      }`}
                      data-testid={`nav-${item.id}`}
                    >
                      <item.icon className="w-4 h-4" />
                    </button>
                  </TooltipTrigger>
                  <TooltipContent side="right">{item.label}</TooltipContent>
                </Tooltip>
              ) : (
                <button
                  key={item.id}
                  onClick={() => handleNavClick(item.id)}
                  className={`w-full flex items-center gap-2 px-2 py-1.5 rounded text-[11px] transition-colors ${
                    activeTab === item.id
                      ? 'bg-primary/10 text-primary'
                      : 'text-muted-foreground hover:bg-muted hover:text-foreground'
                  }`}
                  data-testid={`nav-${item.id}`}
                >
                  <item.icon className="w-3.5 h-3.5 flex-shrink-0" />
                  <span className="truncate">{item.label}</span>
                </button>
              )
            ))}

            {/* Recent Sessions */}
            {!sidebarCollapsed && chatSessions.length > 0 && (
              <>
                <div className="text-[9px] font-medium text-muted-foreground uppercase tracking-wider px-2 py-1 mt-2">
                  Recent
                </div>
                {chatSessions.slice(0, 4).map((session) => (
                  <div
                    key={session._id}
                    className="group flex items-center gap-1 px-2 py-1 rounded text-[10px] hover:bg-muted cursor-pointer"
                    onClick={() => loadChatHistory(session._id)}
                  >
                    <MessageSquare className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                    <span className="truncate flex-1 text-muted-foreground">
                      {session.last_message?.substring(0, 18)}...
                    </span>
                    <button
                      onClick={(e) => { e.stopPropagation(); deleteSession(session._id); }}
                      className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-destructive/20 rounded"
                    >
                      <Trash2 className="w-2.5 h-2.5 text-destructive" />
                    </button>
                  </div>
                ))}
              </>
            )}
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
                <Tooltip>
                  <TooltipTrigger asChild>
                    <div className="w-7 h-7 rounded-full bg-primary/20 flex items-center justify-center text-[10px] font-medium text-primary">
                      {user?.name?.charAt(0) || 'U'}
                    </div>
                  </TooltipTrigger>
                  <TooltipContent side="right">{user?.name}</TooltipContent>
                </Tooltip>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="ghost" size="icon" className="w-7 h-7" onClick={toggleTheme}>
                      {theme === 'dark' ? <Sun className="w-3 h-3" /> : <Moon className="w-3 h-3" />}
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent side="right">Toggle theme</TooltipContent>
                </Tooltip>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <Button variant="ghost" size="icon" className="w-7 h-7" onClick={logout}>
                      <LogOut className="w-3 h-3" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent side="right">Logout</TooltipContent>
                </Tooltip>
              </div>
            )}
          </div>
        </aside>

        {/* Main Content */}
        <main className="flex-1 flex flex-col overflow-hidden">
          {/* Header */}
          <header className="h-11 px-4 flex items-center justify-between border-b border-border bg-card/30">
            <h1 className="text-xs font-semibold text-foreground">
              {navItems.find(n => n.id === activeTab)?.label}
            </h1>

            {/* Model Selector */}
            <div className="flex items-center gap-2">
              <Select
                value={selectedProvider}
                onValueChange={(value) => {
                  setSelectedProvider(value);
                  setSelectedModel(models[value][0].value);
                }}
              >
                <SelectTrigger className="h-7 w-24 text-[10px]" data-testid="provider-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="openai" className="text-[10px]">OpenAI</SelectItem>
                  <SelectItem value="anthropic" className="text-[10px]">Anthropic</SelectItem>
                  <SelectItem value="gemini" className="text-[10px]">Gemini</SelectItem>
                </SelectContent>
              </Select>
              <Select
                value={selectedModel}
                onValueChange={(value) => handleModelChange(selectedProvider, value)}
              >
                <SelectTrigger className="h-7 w-28 text-[10px]" data-testid="model-select">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {models[selectedProvider]?.map((model) => (
                    <SelectItem key={model.value} value={model.value} className="text-[10px]">
                      {model.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </header>

          {/* Content Area */}
          <div className="flex-1 overflow-hidden">
            {/* Chat Tab */}
            {activeTab === 'chat' && (
              <div className="h-full flex">
                <div className="flex-1 flex flex-col">
                  <ScrollArea className="flex-1 px-4 py-3">
                    {messages.length === 0 && !streamingContent ? (
                      <div className="h-full flex items-center justify-center" data-testid="chat-empty">
                        <div className="text-center max-w-md">
                          <Microscope className="w-8 h-8 text-primary/30 mx-auto mb-2" />
                          <h2 className="text-sm font-semibold mb-1">Start a Research Conversation</h2>
                          <p className="text-[10px] text-muted-foreground">
                            Ask questions about medical research, drug mechanisms, disease pathways, or clinical outcomes.
                          </p>
                          <div className="mt-3 flex flex-wrap gap-1 justify-center">
                            {[
                              'Biomarkers for pembrolizumab response',
                              'KRAS mutations in lung cancer',
                              'COVID-19 vaccine efficacy'
                            ].map((q, i) => (
                              <button
                                key={i}
                                onClick={() => setChatInput(q)}
                                className="px-2 py-1 text-[9px] bg-muted rounded hover:bg-muted/80 transition-colors"
                              >
                                {q}
                              </button>
                            ))}
                          </div>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-3 max-w-4xl pb-4">
                        {messages.map((msg, i) => (
                          <div
                            key={i}
                            className={`animate-fadeIn ${msg.role === 'user' ? 'ml-12' : 'mr-12'}`}
                            data-testid={`message-${i}`}
                          >
                            <div className={`p-3 rounded-lg ${
                              msg.role === 'user' ? 'message-user' : 'message-assistant'
                            }`}>
                              <div className="text-[11px] whitespace-pre-wrap">{msg.content}</div>
                              {msg.citations?.length > 0 && (
                                <div className="mt-2 pt-2 border-t border-border/50">
                                  <div className="text-[9px] text-muted-foreground mb-1">Citations:</div>
                                  <div className="flex flex-wrap gap-1">
                                    {msg.citations.map((cite, j) => (
                                      <a
                                        key={j}
                                        href={cite.url}
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        className="citation-link"
                                        title={cite.title}
                                      >
                                        {j + 1}
                                      </a>
                                    ))}
                                  </div>
                                </div>
                              )}
                              {msg.model_used && (
                                <div className="mt-1 text-[9px] text-muted-foreground">{msg.model_used}</div>
                              )}
                            </div>
                          </div>
                        ))}
                        {streamingContent && (
                          <div className="mr-12 animate-fadeIn">
                            <div className="p-3 rounded-lg message-assistant">
                              <div className="text-[11px] whitespace-pre-wrap">{streamingContent}</div>
                              <span className="inline-block w-1 h-3 bg-primary/60 animate-pulse ml-0.5" />
                            </div>
                          </div>
                        )}
                        {loading && !streamingContent && (
                          <div className="mr-12 animate-fadeIn">
                            <div className="p-3 rounded-lg message-assistant">
                              <div className="loading-dots"><span></span><span></span><span></span></div>
                            </div>
                          </div>
                        )}
                        <div ref={messagesEndRef} />
                      </div>
                    )}
                  </ScrollArea>

                  <div className="px-4 py-3 border-t border-border bg-card/30">
                    <div className="max-w-4xl flex gap-2">
                      <Input
                        value={chatInput}
                        onChange={(e) => setChatInput(e.target.value)}
                        onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                        placeholder="Ask about medical research..."
                        className="h-8 text-[11px]"
                        disabled={loading}
                        data-testid="chat-input"
                      />
                      <Button size="sm" className="h-8 px-3" onClick={sendMessage} disabled={loading || !chatInput.trim()} data-testid="send-btn">
                        <Send className="w-3.5 h-3.5" />
                      </Button>
                    </div>
                  </div>
                </div>

                {messages.some(m => m.citations?.length > 0) && (
                  <div className="w-56 border-l border-border bg-muted/20 p-3 overflow-y-auto">
                    <h3 className="text-[10px] font-semibold mb-2">Referenced Papers</h3>
                    <div className="space-y-2">
                      {messages
                        .filter(m => m.citations?.length > 0)
                        .flatMap(m => m.citations)
                        .filter((cite, i, arr) => arr.findIndex(c => c.paper_id === cite.paper_id) === i)
                        .slice(0, 8)
                        .map((cite, i) => (
                          <div key={i} className="p-2 rounded bg-card border border-border">
                            <div className="text-[9px] font-medium line-clamp-2">{cite.title}</div>
                            <div className="text-[8px] text-muted-foreground mt-0.5">{cite.authors?.slice(0, 2).join(', ')}</div>
                            <a href={cite.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-[8px] text-primary mt-1">
                              View <ExternalLink className="w-2 h-2" />
                            </a>
                          </div>
                        ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Search Tab */}
            {activeTab === 'search' && (
              <div className="h-full px-4 py-3 overflow-y-auto" data-testid="search-tab">
                <div className="flex gap-2 mb-3">
                  <Input
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && performSearch()}
                    placeholder="Search papers with natural language..."
                    className="h-8 text-[11px]"
                    data-testid="search-input"
                  />
                  <Button size="sm" className="h-8" onClick={performSearch} disabled={searchLoading} data-testid="search-btn">
                    {searchLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                  </Button>
                </div>

                {searchResults.length > 0 && (
                  <div className="space-y-2">
                    <div className="text-[10px] text-muted-foreground mb-2">{searchResults.length} results</div>
                    {searchResults.map((paper, i) => (
                      <div key={i} className="paper-card" data-testid={`search-result-${i}`}>
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex-1 min-w-0">
                            <h3 className="text-[11px] font-medium line-clamp-2">{paper.title}</h3>
                            <div className="text-[9px] text-muted-foreground mt-0.5">
                              {paper.authors?.slice(0, 3).join(', ')}{paper.authors?.length > 3 && ' et al.'}
                            </div>
                            <p className="text-[9px] text-muted-foreground mt-1 line-clamp-2">{paper.abstract}</p>
                            <div className="flex items-center gap-2 mt-1.5">
                              <Badge variant="outline" className="text-[8px] h-4 px-1">{paper.source}</Badge>
                              {paper.relevance_score && (
                                <span className="text-[8px] text-primary">{(paper.relevance_score * 100).toFixed(0)}% match</span>
                              )}
                            </div>
                          </div>
                          <Button variant="ghost" size="icon" className="w-6 h-6 flex-shrink-0" onClick={() => savePaper(paper.paper_id)}>
                            <Bookmark className="w-3 h-3" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Library Tab */}
            {activeTab === 'library' && (
              <div className="h-full px-4 py-3 overflow-y-auto" data-testid="library-tab">
                <div className="flex items-center justify-between mb-3">
                  <Tabs defaultValue="all">
                    <TabsList className="h-7">
                      <TabsTrigger value="all" className="text-[9px] h-6 px-2">All Papers</TabsTrigger>
                      <TabsTrigger value="saved" className="text-[9px] h-6 px-2">Saved</TabsTrigger>
                    </TabsList>
                  </Tabs>
                </div>

                {papersLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-5 h-5 animate-spin text-primary" />
                  </div>
                ) : papers.length > 0 ? (
                  <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-2">
                    {papers.map((paper, i) => (
                      <div key={i} className="paper-card" data-testid={`paper-${i}`}>
                        <h3 className="text-[11px] font-medium line-clamp-2">{paper.title}</h3>
                        <div className="text-[9px] text-muted-foreground mt-0.5">
                          {paper.authors?.slice(0, 2).join(', ')}{paper.authors?.length > 2 && ' et al.'}
                        </div>
                        <p className="text-[9px] text-muted-foreground mt-1 line-clamp-2">{paper.abstract}</p>
                        <div className="flex items-center gap-1.5 mt-2">
                          <Badge variant="outline" className="text-[8px] h-4 px-1">{paper.source}</Badge>
                          {paper.entities?.drugs?.[0] && <span className="entity-badge entity-badge-drug">{paper.entities.drugs[0]}</span>}
                          {paper.entities?.diseases?.[0] && <span className="entity-badge entity-badge-disease">{paper.entities.diseases[0]}</span>}
                        </div>
                        <div className="flex items-center gap-1 mt-2">
                          <Button variant="ghost" size="sm" className="h-5 text-[9px] px-1.5" onClick={() => savePaper(paper.paper_id)}>
                            <Bookmark className="w-2.5 h-2.5 mr-1" />Save
                          </Button>
                          {paper.url && (
                            <a href={paper.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 px-1.5 h-5 text-[9px] text-primary hover:underline">
                              View <ExternalLink className="w-2.5 h-2.5" />
                            </a>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <FileText className="w-8 h-8 text-muted-foreground/30 mx-auto mb-2" />
                    <p className="text-[10px] text-muted-foreground">No papers yet. Start by ingesting papers.</p>
                  </div>
                )}
              </div>
            )}

            {/* Graph Tab */}
            {activeTab === 'graph' && (
              <div className="h-full px-4 py-3 overflow-y-auto" data-testid="graph-tab">
                {graphStats && (
                  <div className="grid grid-cols-4 gap-2 mb-3">
                    {[
                      { label: 'Papers', value: graphStats.total_papers || 0 },
                      { label: 'Entities', value: graphStats.total_entities || 0 },
                      { label: 'Relationships', value: graphStats.total_relationships || 0 },
                      { label: 'Types', value: Object.keys(graphStats.entity_types || {}).length }
                    ].map((stat, i) => (
                      <div key={i} className="p-2 rounded-lg border border-border bg-card">
                        <div className="text-lg font-bold text-primary">{stat.value}</div>
                        <div className="text-[9px] text-muted-foreground">{stat.label}</div>
                      </div>
                    ))}
                  </div>
                )}

                <div className="flex gap-2 mb-3">
                  <Input
                    value={graphEntity}
                    onChange={(e) => setGraphEntity(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && queryGraph()}
                    placeholder="Search entity (e.g., pembrolizumab, melanoma)..."
                    className="h-8 text-[11px]"
                    data-testid="graph-search-input"
                  />
                  <Button size="sm" className="h-8" onClick={queryGraph} disabled={graphLoading} data-testid="graph-search-btn">
                    {graphLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Network className="w-3.5 h-3.5" />}
                  </Button>
                </div>

                {graphData && (graphData.entity || graphData.relationships?.length > 0) ? (
                  <div className="grid grid-cols-3 gap-3">
                    {/* Interactive Graph Visualization */}
                    <div className="col-span-2">
                      <div className="flex items-center gap-2 mb-2">
                        <Network className="w-3.5 h-3.5 text-primary" />
                        <h3 className="text-[10px] font-semibold">Knowledge Graph</h3>
                        <span className="text-[9px] text-muted-foreground ml-auto">Drag nodes to reposition. Scroll to zoom.</span>
                      </div>
                      <KnowledgeGraphViz 
                        data={graphData} 
                        onNodeClick={(name) => setGraphEntity(name)}
                        width={700}
                        height={400}
                      />
                    </div>

                    {/* Side Panel */}
                    <div className="space-y-3">
                      {/* Entity Info */}
                      {graphData.entity && (
                        <div className="p-3 rounded-lg border border-border bg-card">
                          <div className="flex items-center gap-2 mb-1">
                            <span className={`entity-badge ${getEntityColor(graphData.entity.entity_type)}`}>
                              {graphData.entity.entity_type}
                            </span>
                            <span className="text-sm font-semibold">{graphData.entity.name}</span>
                          </div>
                          <div className="text-[9px] text-muted-foreground">
                            Found in {graphData.entity.paper_ids?.length || 0} papers
                          </div>
                        </div>
                      )}

                      {/* Relationships List */}
                      {graphData.relationships?.length > 0 && (
                        <div className="p-3 rounded-lg border border-border bg-card">
                          <h3 className="text-[10px] font-semibold mb-2">
                            Relationships ({graphData.relationships.length})
                          </h3>
                          <div className="space-y-1 max-h-48 overflow-y-auto">
                            {graphData.relationships.slice(0, 15).map((rel, i) => (
                              <div key={i} className="flex items-center gap-1 p-1 rounded bg-muted/30 text-[9px]">
                                <span className={`entity-badge ${getEntityColor(rel.source_type)}`}>
                                  {rel.source_name?.substring(0, 8)}
                                </span>
                                <ChevronRight className="w-2.5 h-2.5 text-muted-foreground flex-shrink-0" />
                                <span className="text-[8px] text-muted-foreground">{rel.relationship_type}</span>
                                <ChevronRight className="w-2.5 h-2.5 text-muted-foreground flex-shrink-0" />
                                <span className={`entity-badge ${getEntityColor(rel.target_type)}`}>
                                  {rel.target_name?.substring(0, 8)}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Connected Entities */}
                      {graphData.connected_entities?.length > 0 && (
                        <div className="p-3 rounded-lg border border-border bg-card">
                          <h3 className="text-[10px] font-semibold mb-2">
                            Connected ({graphData.connected_entities.length})
                          </h3>
                          <div className="flex flex-wrap gap-1 max-h-32 overflow-y-auto">
                            {graphData.connected_entities.map((ent, i) => (
                              <button
                                key={i}
                                onClick={() => setGraphEntity(ent.name)}
                                className={`entity-badge ${getEntityColor(ent.entity_type)} cursor-pointer hover:opacity-80`}
                              >
                                {ent.name}
                              </button>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-12">
                    <Network className="w-10 h-10 text-muted-foreground/30 mx-auto mb-3" />
                    <h3 className="text-sm font-semibold mb-1">Explore the Knowledge Graph</h3>
                    <p className="text-[10px] text-muted-foreground mb-4">
                      Search for an entity to visualize its relationships with drugs, diseases, genes, and biomarkers.
                    </p>
                    <div className="flex flex-wrap gap-1.5 justify-center">
                      {['pembrolizumab', 'melanoma', 'BRCA1', 'covid-19', 'cancer'].map((q, i) => (
                        <button
                          key={i}
                          onClick={() => { setGraphEntity(q); queryGraph(); }}
                          className="px-2 py-1 text-[9px] bg-muted rounded hover:bg-muted/80 transition-colors"
                        >
                          {q}
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Trends Tab */}
            {activeTab === 'trends' && (
              <div className="h-full px-4 py-3 overflow-y-auto" data-testid="trends-tab">
                <div className="flex items-center justify-between mb-3">
                  <p className="text-[9px] text-muted-foreground">Emerging topics, hot research areas, and entity analytics</p>
                  <Button variant="outline" size="sm" className="h-6 text-[9px]" onClick={loadTrendsOverview} disabled={trendsLoading}>
                    {trendsLoading ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : <Activity className="w-3 h-3 mr-1" />}
                    Refresh
                  </Button>
                </div>

                {trendsLoading && !trendsOverview ? (
                  <div className="flex items-center justify-center py-12">
                    <Loader2 className="w-5 h-5 animate-spin text-primary" />
                  </div>
                ) : trendsOverview ? (
                  <div className="space-y-3">
                    {/* Stats */}
                    <div className="grid grid-cols-4 gap-2">
                      {[
                        { icon: BarChart3, label: 'Papers', value: Object.values(trendsOverview.papers_by_source || {}).reduce((a, b) => a + b, 0), color: 'text-primary' },
                        { icon: TrendingUp, label: 'Top Entities', value: trendsOverview.top_entities?.length || 0, color: 'text-green-500' },
                        { icon: Flame, label: 'Hot Relationships', value: trendsOverview.hot_relationships?.length || 0, color: 'text-orange-500' },
                        { icon: Clock, label: 'Trending', value: trendsOverview.trending_topics?.length || 0, color: 'text-blue-500' }
                      ].map((stat, i) => (
                        <div key={i} className="p-2 rounded-lg border border-border bg-card">
                          <div className="flex items-center gap-1.5 mb-1">
                            <stat.icon className={`w-3.5 h-3.5 ${stat.color}`} />
                            <span className="text-[9px] text-muted-foreground">{stat.label}</span>
                          </div>
                          <div className="text-xl font-bold">{stat.value}</div>
                        </div>
                      ))}
                    </div>

                    {/* Charts Row */}
                    <div className="grid grid-cols-3 gap-3">
                      {/* Timeline Chart */}
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <LineChart className="w-3.5 h-3.5 text-primary" />Publication Timeline
                        </h3>
                        <TimelineChart data={trendsOverview.papers_by_year} height={160} />
                      </div>

                      {/* Source Distribution */}
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <BarChart3 className="w-3.5 h-3.5 text-blue-500" />Source Distribution
                        </h3>
                        <SourcePieChart data={trendsOverview.papers_by_source} height={160} />
                      </div>

                      {/* Entity Type Distribution */}
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <Activity className="w-3.5 h-3.5 text-purple-500" />Entity Types
                        </h3>
                        <EntityTypeChart data={trendsOverview.entities_by_type} height={160} />
                      </div>
                    </div>

                    {/* Trending Topics */}
                    {trendsOverview.trending_topics?.length > 0 && (
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <TrendingUp className="w-3.5 h-3.5 text-primary" />Trending Topics
                        </h3>
                        <div className="grid grid-cols-2 gap-3">
                          <div className="flex flex-wrap gap-1 content-start">
                            {trendsOverview.trending_topics.slice(0, 12).map((topic, i) => (
                              <div key={i} className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9px] border ${getEntityColor(topic.type)}`}>
                                <span className="font-medium">{topic.name}</span>
                                <span className="text-[8px] opacity-70">{topic.count}</span>
                              </div>
                            ))}
                          </div>
                          <TrendingLineChart data={trendsOverview.trending_topics} height={120} />
                        </div>
                      </div>
                    )}

                    {/* Two Columns - Charts */}
                    <div className="grid grid-cols-2 gap-3">
                      {/* Most Cited Entities - Bar Chart */}
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <BarChart3 className="w-3.5 h-3.5 text-primary" />Most Cited Entities
                        </h3>
                        <EntityBarChart data={trendsOverview.top_entities} height={200} />
                      </div>

                      {/* Hot Relationships - Chart */}
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <Flame className="w-3.5 h-3.5 text-orange-500" />Relationship Strength
                        </h3>
                        <RelationshipChart data={trendsOverview.hot_relationships} height={200} />
                      </div>
                    </div>

                    {/* Hot Research Areas */}
                    {emergingResearch?.hot_research_areas?.length > 0 && (
                      <div className="p-3 rounded-lg border border-border bg-card">
                        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                          <Activity className="w-3.5 h-3.5 text-green-500" />Hot Research Areas
                        </h3>
                        <div className="grid grid-cols-5 gap-2">
                          {emergingResearch.hot_research_areas.slice(0, 10).map((area, i) => (
                            <div key={i} className="p-2 rounded border border-border bg-muted/20 text-center">
                              <div className="text-[9px] font-medium text-red-600 dark:text-red-400">{area.disease}</div>
                              <div className="text-[8px] text-muted-foreground">+</div>
                              <div className="text-[9px] font-medium text-blue-600 dark:text-blue-400">{area.drug}</div>
                              <div className="text-[8px] text-muted-foreground mt-1">Score: {area.combined_score}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {/* Entity Analysis */}
                    <div className="p-3 rounded-lg border border-border bg-card">
                      <h3 className="text-[10px] font-semibold mb-2">Entity Type Analysis</h3>
                      <Tabs value={selectedTrendType} onValueChange={setSelectedTrendType}>
                        <TabsList className="h-6 mb-2">
                          {['drugs', 'diseases', 'genes', 'biomarkers'].map((type) => (
                            <TabsTrigger key={type} value={type} className="text-[9px] h-5 px-2 capitalize">{type}</TabsTrigger>
                          ))}
                        </TabsList>
                      </Tabs>
                      {trendsOverview.entities_by_type?.[selectedTrendType]?.length > 0 && (
                        <div className="grid grid-cols-5 gap-1.5">
                          {trendsOverview.entities_by_type[selectedTrendType].slice(0, 10).map((entity, i) => (
                            <div
                              key={i}
                              className={`p-1.5 rounded border ${getEntityColor(selectedTrendType)} cursor-pointer hover:opacity-80`}
                              onClick={() => { setGraphEntity(entity.name); setActiveTab('graph'); }}
                            >
                              <div className="text-[9px] font-medium truncate">{entity.name}</div>
                              <div className="text-[8px] opacity-70">{entity.paper_count} papers</div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ) : (
                  <div className="text-center py-12">
                    <TrendingUp className="w-8 h-8 text-muted-foreground/30 mx-auto mb-2" />
                    <p className="text-[10px] text-muted-foreground mb-3">Ingest papers to see research trends</p>
                    <Button size="sm" variant="outline" onClick={() => setActiveTab('ingest')}>
                      <Download className="w-3 h-3 mr-1" />Ingest Papers
                    </Button>
                  </div>
                )}
              </div>
            )}

            {/* Alerts Tab */}
            {activeTab === 'alerts' && (
              <div className="h-full px-4 py-3 overflow-y-auto" data-testid="alerts-tab">
                <div className="max-w-2xl">
                  {/* Create Alert */}
                  <div className="p-3 rounded-lg border border-border bg-card mb-4">
                    <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                      <Activity className="w-3.5 h-3.5 text-primary" />Create Research Alert
                    </h3>
                    <p className="text-[9px] text-muted-foreground mb-2">
                      Get notified when new papers matching your query are published.
                    </p>
                    <div className="grid grid-cols-3 gap-2">
                      <Input
                        value={newAlertName}
                        onChange={(e) => setNewAlertName(e.target.value)}
                        placeholder="Alert name..."
                        className="h-8 text-[11px]"
                      />
                      <Input
                        value={newAlertQuery}
                        onChange={(e) => setNewAlertQuery(e.target.value)}
                        placeholder="Search query (e.g., KRAS lung cancer)..."
                        className="h-8 text-[11px] col-span-1"
                      />
                      <Button size="sm" className="h-8" onClick={createAlert} disabled={!newAlertName.trim() || !newAlertQuery.trim()}>
                        <Plus className="w-3 h-3 mr-1" />Create Alert
                      </Button>
                    </div>
                  </div>

                  {/* Unread Badge */}
                  {unreadCount > 0 && (
                    <div className="p-2 rounded-lg bg-primary/10 border border-primary/30 mb-3 flex items-center justify-between">
                      <span className="text-[10px] text-primary font-medium">{unreadCount} new paper matches found!</span>
                      <Button variant="ghost" size="sm" className="h-6 text-[9px]" onClick={() => axios.post(`${API}/alerts/matches/mark-read`, {}, { withCredentials: true }).then(loadAlerts)}>
                        Mark all read
                      </Button>
                    </div>
                  )}

                  {/* Alerts List */}
                  {alertsLoading ? (
                    <div className="flex items-center justify-center py-8">
                      <Loader2 className="w-5 h-5 animate-spin text-primary" />
                    </div>
                  ) : alerts.length > 0 ? (
                    <div className="space-y-2">
                      {alerts.map((alert) => (
                        <div key={alert.alert_id} className={`p-3 rounded-lg border bg-card ${alert.enabled ? 'border-border' : 'border-border/50 opacity-60'}`}>
                          <div className="flex items-start justify-between gap-2">
                            <div className="flex-1">
                              <div className="flex items-center gap-2">
                                <h4 className="text-[11px] font-medium">{alert.name}</h4>
                                {alert.enabled ? (
                                  <Badge variant="outline" className="text-[8px] h-4 px-1 bg-green-500/10 text-green-600 border-green-500/30">Active</Badge>
                                ) : (
                                  <Badge variant="outline" className="text-[8px] h-4 px-1">Paused</Badge>
                                )}
                              </div>
                              <p className="text-[9px] text-muted-foreground mt-0.5">Query: {alert.query}</p>
                              <div className="flex items-center gap-3 mt-1 text-[8px] text-muted-foreground">
                                <span>Sources: {alert.sources?.join(', ')}</span>
                                <span>Matches: {alert.matches_count || 0}</span>
                                {alert.last_run && <span>Last run: {new Date(alert.last_run).toLocaleDateString()}</span>}
                              </div>
                            </div>
                            <div className="flex items-center gap-1">
                              <Button variant="ghost" size="icon" className="w-6 h-6" onClick={() => runAlert(alert.alert_id)}>
                                <Activity className="w-3 h-3" />
                              </Button>
                              <Button variant="ghost" size="icon" className="w-6 h-6" onClick={() => toggleAlert(alert.alert_id)}>
                                {alert.enabled ? <Moon className="w-3 h-3" /> : <Sun className="w-3 h-3" />}
                              </Button>
                              <Button variant="ghost" size="icon" className="w-6 h-6 text-destructive" onClick={() => deleteAlert(alert.alert_id)}>
                                <Trash2 className="w-3 h-3" />
                              </Button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <Activity className="w-8 h-8 text-muted-foreground/30 mx-auto mb-2" />
                      <p className="text-[10px] text-muted-foreground">No alerts yet. Create one to monitor research topics.</p>
                    </div>
                  )}

                  {/* Quick Alert Suggestions */}
                  <div className="mt-4 p-3 rounded-lg border border-border bg-muted/20">
                    <h4 className="text-[9px] font-medium mb-2">Quick Alert Ideas</h4>
                    <div className="flex flex-wrap gap-1">
                      {['CAR-T therapy', 'CRISPR clinical trials', 'COVID variants', 'cancer biomarkers', 'AI diagnostics'].map((q, i) => (
                        <button key={i} onClick={() => { setNewAlertName(q); setNewAlertQuery(q); }} className="px-2 py-1 text-[9px] bg-card rounded border border-border hover:border-primary/30 transition-colors">
                          {q}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Ingest Tab */}
            {activeTab === 'ingest' && (
              <div className="h-full px-4 py-3 overflow-y-auto" data-testid="ingest-tab">
                <div className="max-w-xl">
                  {/* Master Ingest All Sources */}
                  <div className="p-4 rounded-lg border-2 border-primary/30 bg-primary/5 mb-4">
                    <h3 className="text-[11px] font-semibold mb-1 flex items-center gap-2">
                      <Database className="w-4 h-4 text-primary" />
                      Ingest All Sources (5-Layer Pipeline)
                    </h3>
                    <p className="text-[9px] text-muted-foreground mb-3">
                      Automatically fetch from PubMed, PMC, bioRxiv, medRxiv, and ClinicalTrials.gov with NLP processing.
                    </p>
                    <Button 
                      className="w-full h-9 text-[11px]" 
                      onClick={ingestAllSources} 
                      disabled={ingestAllLoading}
                      data-testid="ingest-all-btn"
                    >
                      {ingestAllLoading ? (
                        <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" />Running Full Pipeline...</>
                      ) : (
                        <><Database className="w-3.5 h-3.5 mr-1" />Run Full Ingestion Pipeline</>
                      )}
                    </Button>
                    {pipelineStatus?.running && (
                      <div className="mt-3 p-3 rounded bg-card border border-primary/30">
                        <div className="flex items-center gap-2 mb-2">
                          <Loader2 className="w-3 h-3 animate-spin text-primary" />
                          <span className="text-[10px] font-medium">Processing: {pipelineStatus.current_query}</span>
                        </div>
                        <Progress value={(pipelineStatus.progress / Math.max(pipelineStatus.total_queries, 1)) * 100} className="h-1.5 mb-2" />
                        <div className="text-[9px] text-muted-foreground">
                          {pipelineStatus.progress}/{pipelineStatus.total_queries} queries 
                          {' | '}Ingested: {Object.values(pipelineStatus.results || {}).reduce((s, r) => s + (r.ingested || 0), 0)} papers
                        </div>
                      </div>
                    )}
                    {ingestAllResult && !pipelineStatus?.running && (
                      <div className="mt-3 p-2 rounded bg-card border border-border">
                        <div className="text-[10px] font-medium text-primary mb-1">{ingestAllResult.message}</div>
                        <div className="grid grid-cols-5 gap-1 text-[9px]">
                          {Object.entries(ingestAllResult.results || {}).map(([source, data]) => (
                            <div key={source} className="text-center p-1 bg-muted/30 rounded">
                              <div className="font-medium capitalize">{source}</div>
                              <div className="text-muted-foreground">{data.ingested}/{data.found}</div>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="text-[9px] text-muted-foreground text-center mb-3">— or ingest by query —</div>

                  <div className="space-y-2">
                    <div>
                      <label className="text-[9px] font-medium mb-1 block">Data Source</label>
                      <Select value={ingestSource} onValueChange={setIngestSource}>
                        <SelectTrigger className="h-8 text-[11px]" data-testid="ingest-source-select">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="pubmed" className="text-[11px]">PubMed</SelectItem>
                          <SelectItem value="pmc" className="text-[11px]">PubMed Central (PMC)</SelectItem>
                          <SelectItem value="biorxiv" className="text-[11px]">bioRxiv</SelectItem>
                          <SelectItem value="medrxiv" className="text-[11px]">medRxiv</SelectItem>
                          <SelectItem value="clinicaltrials" className="text-[11px]">ClinicalTrials.gov</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>

                    <div>
                      <label className="text-[9px] font-medium mb-1 block">Search Query</label>
                      <Input
                        value={ingestQuery}
                        onChange={(e) => setIngestQuery(e.target.value)}
                        placeholder="e.g., KRAS lung cancer, pembrolizumab melanoma..."
                        className="h-8 text-[11px]"
                        data-testid="ingest-query-input"
                      />
                    </div>

                    <Button className="w-full h-8 text-[11px]" onClick={ingestPapers} disabled={ingestLoading || !ingestQuery.trim()} data-testid="ingest-btn">
                      {ingestLoading ? (
                        <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" />Ingesting...</>
                      ) : (
                        <><Download className="w-3.5 h-3.5 mr-1" />Ingest Papers</>
                      )}
                    </Button>

                    {ingestResult && (
                      <div className={`p-2 rounded-lg text-[10px] ${ingestResult.error ? 'bg-destructive/10 border border-destructive/30 text-destructive' : 'bg-primary/10 border border-primary/30'}`}>
                        {ingestResult.error ? ingestResult.error : (
                          <><span className="font-medium text-primary">{ingestResult.message}</span><br />Found {ingestResult.total_found}, ingested {ingestResult.ingested} new</>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="mt-4">
                    <h3 className="text-[10px] font-semibold mb-2">Quick Suggestions</h3>
                    <div className="flex flex-wrap gap-1">
                      {['cancer immunotherapy', 'CRISPR gene editing', 'COVID-19 treatment', 'Alzheimer disease', 'diabetes insulin'].map((q, i) => (
                        <button key={i} onClick={() => setIngestQuery(q)} className="px-2 py-1 text-[9px] bg-muted rounded hover:bg-muted/80 transition-colors">{q}</button>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>
        </main>
      </div>
    </TooltipProvider>
  );
};

export default Dashboard;
