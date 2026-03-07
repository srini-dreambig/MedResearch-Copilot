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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Badge } from '@/components/ui/badge';
import {
  Microscope,
  MessageSquare,
  Search,
  BookOpen,
  GitBranch,
  Settings,
  LogOut,
  Send,
  Plus,
  Sun,
  Moon,
  ChevronRight,
  ExternalLink,
  Bookmark,
  BookmarkCheck,
  Loader2,
  Database,
  FileText,
  Trash2,
  Download,
  RefreshCw
} from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const Dashboard = () => {
  const { user, logout, updatePreferences } = useAuth();
  const { theme, toggleTheme } = useTheme();
  
  // State
  const [activeTab, setActiveTab] = useState('chat');
  const [chatInput, setChatInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [chatSessions, setChatSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [loading, setLoading] = useState(false);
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

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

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

  // Send chat message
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
    setChatInput('');
    setLoading(true);

    try {
      const response = await axios.post(`${API}/chat/message`, {
        message: chatInput,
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
    } catch (error) {
      console.error('Chat error:', error);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Sorry, an error occurred. Please try again.',
        created_at: new Date().toISOString()
      }]);
    } finally {
      setLoading(false);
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
      // Embed papers after ingestion
      await axios.post(`${API}/papers/embed`, {}, { withCredentials: true });
      loadPapers();
      loadGraphStats();
    } catch (error) {
      console.error('Ingest error:', error);
      setIngestResult({ error: 'Failed to ingest papers' });
    } finally {
      setIngestLoading(false);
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

  return (
    <div className="flex h-screen bg-background" data-testid="dashboard">
      {/* Sidebar */}
      <aside className="w-52 border-r border-border flex flex-col bg-card/50">
        {/* Logo */}
        <div className="h-12 px-3 flex items-center gap-2 border-b border-border">
          <Microscope className="w-4 h-4 text-primary" />
          <span className="text-xs font-semibold">MedResearch Copilot</span>
        </div>

        {/* New Chat */}
        <div className="p-2">
          <Button
            variant="outline"
            size="sm"
            className="w-full h-8 text-xs justify-start"
            onClick={createNewSession}
            data-testid="new-chat-btn"
          >
            <Plus className="w-3 h-3 mr-2" />
            New Chat
          </Button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 px-2 py-1 space-y-0.5">
          <div className="text-[10px] font-medium text-muted-foreground uppercase tracking-wider px-2 py-1">
            Features
          </div>
          {[
            { id: 'chat', icon: MessageSquare, label: 'Research Chat' },
            { id: 'search', icon: Search, label: 'Semantic Search' },
            { id: 'library', icon: BookOpen, label: 'Paper Library' },
            { id: 'graph', icon: GitBranch, label: 'Knowledge Graph' },
            { id: 'ingest', icon: Database, label: 'Ingest Papers' }
          ].map((item) => (
            <button
              key={item.id}
              onClick={() => {
                setActiveTab(item.id);
                if (item.id === 'library') loadPapers();
              }}
              className={`w-full flex items-center gap-2 px-2 py-1.5 rounded text-xs transition-colors ${
                activeTab === item.id
                  ? 'bg-primary/10 text-primary'
                  : 'text-muted-foreground hover:bg-muted hover:text-foreground'
              }`}
              data-testid={`nav-${item.id}`}
            >
              <item.icon className="w-3.5 h-3.5" />
              {item.label}
            </button>
          ))}

          {/* Recent Sessions */}
          {chatSessions.length > 0 && (
            <>
              <div className="text-[10px] font-medium text-muted-foreground uppercase tracking-wider px-2 py-1 mt-3">
                Recent Chats
              </div>
              {chatSessions.slice(0, 5).map((session) => (
                <div
                  key={session._id}
                  className="group flex items-center gap-1 px-2 py-1 rounded text-xs hover:bg-muted cursor-pointer"
                  onClick={() => loadChatHistory(session._id)}
                >
                  <MessageSquare className="w-3 h-3 text-muted-foreground flex-shrink-0" />
                  <span className="truncate flex-1 text-muted-foreground">
                    {session.last_message?.substring(0, 20)}...
                  </span>
                  <button
                    onClick={(e) => { e.stopPropagation(); deleteSession(session._id); }}
                    className="opacity-0 group-hover:opacity-100 p-0.5 hover:bg-destructive/20 rounded"
                  >
                    <Trash2 className="w-3 h-3 text-destructive" />
                  </button>
                </div>
              ))}
            </>
          )}
        </nav>

        {/* User Section */}
        <div className="p-2 border-t border-border">
          <div className="flex items-center gap-2 px-2 py-1">
            <div className="w-6 h-6 rounded-full bg-primary/20 flex items-center justify-center text-[10px] font-medium text-primary">
              {user?.name?.charAt(0) || 'U'}
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-xs font-medium truncate">{user?.name}</div>
              <div className="text-[10px] text-muted-foreground truncate">{user?.email}</div>
            </div>
          </div>
          <div className="flex items-center gap-1 mt-2 px-2">
            <Button
              variant="ghost"
              size="icon"
              className="w-7 h-7"
              onClick={toggleTheme}
              data-testid="theme-toggle-sidebar"
            >
              {theme === 'dark' ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="w-7 h-7"
              onClick={logout}
              data-testid="logout-btn"
            >
              <LogOut className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Header */}
        <header className="h-12 px-4 flex items-center justify-between border-b border-border bg-card/30">
          <div className="flex items-center gap-3">
            <Tabs value={activeTab} onValueChange={setActiveTab}>
              <TabsList className="h-8">
                <TabsTrigger value="chat" className="text-xs h-7 px-2">Chat</TabsTrigger>
                <TabsTrigger value="search" className="text-xs h-7 px-2">Search</TabsTrigger>
                <TabsTrigger value="library" className="text-xs h-7 px-2" onClick={loadPapers}>Library</TabsTrigger>
                <TabsTrigger value="graph" className="text-xs h-7 px-2">Graph</TabsTrigger>
              </TabsList>
            </Tabs>
          </div>

          {/* Model Selector */}
          <div className="flex items-center gap-2">
            <Select
              value={selectedProvider}
              onValueChange={(value) => {
                setSelectedProvider(value);
                setSelectedModel(models[value][0].value);
              }}
            >
              <SelectTrigger className="h-7 w-24 text-xs" data-testid="provider-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="openai" className="text-xs">OpenAI</SelectItem>
                <SelectItem value="anthropic" className="text-xs">Anthropic</SelectItem>
                <SelectItem value="gemini" className="text-xs">Gemini</SelectItem>
              </SelectContent>
            </Select>
            <Select
              value={selectedModel}
              onValueChange={(value) => handleModelChange(selectedProvider, value)}
            >
              <SelectTrigger className="h-7 w-32 text-xs" data-testid="model-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {models[selectedProvider]?.map((model) => (
                  <SelectItem key={model.value} value={model.value} className="text-xs">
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
              {/* Messages */}
              <div className="flex-1 flex flex-col">
                <ScrollArea className="flex-1 p-4">
                  {messages.length === 0 ? (
                    <div className="h-full flex items-center justify-center" data-testid="chat-empty">
                      <div className="text-center max-w-sm">
                        <Microscope className="w-10 h-10 text-primary/30 mx-auto mb-3" />
                        <h2 className="text-sm font-semibold mb-1">Start a Research Conversation</h2>
                        <p className="text-xs text-muted-foreground">
                          Ask questions about medical research, drug mechanisms, disease pathways, or clinical outcomes.
                        </p>
                        <div className="mt-4 flex flex-wrap gap-1.5 justify-center">
                          {[
                            'Biomarkers for pembrolizumab response',
                            'KRAS mutations in lung cancer',
                            'COVID-19 vaccine efficacy'
                          ].map((q, i) => (
                            <button
                              key={i}
                              onClick={() => setChatInput(q)}
                              className="px-2 py-1 text-[10px] bg-muted rounded hover:bg-muted/80 transition-colors"
                            >
                              {q}
                            </button>
                          ))}
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="space-y-3 max-w-3xl mx-auto pb-4">
                      {messages.map((msg, i) => (
                        <div
                          key={i}
                          className={`animate-fadeIn ${msg.role === 'user' ? 'ml-8' : 'mr-8'}`}
                          data-testid={`message-${i}`}
                        >
                          <div className={`p-3 rounded-lg ${
                            msg.role === 'user' ? 'message-user' : 'message-assistant'
                          }`}>
                            <div className="text-xs whitespace-pre-wrap">{msg.content}</div>
                            {msg.citations?.length > 0 && (
                              <div className="mt-2 pt-2 border-t border-border/50">
                                <div className="text-[10px] text-muted-foreground mb-1">Citations:</div>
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
                              <div className="mt-1 text-[10px] text-muted-foreground">
                                {msg.model_used}
                              </div>
                            )}
                          </div>
                        </div>
                      ))}
                      {loading && (
                        <div className="mr-8 animate-fadeIn">
                          <div className="p-3 rounded-lg message-assistant">
                            <div className="loading-dots">
                              <span></span>
                              <span></span>
                              <span></span>
                            </div>
                          </div>
                        </div>
                      )}
                      <div ref={messagesEndRef} />
                    </div>
                  )}
                </ScrollArea>

                {/* Chat Input */}
                <div className="p-3 border-t border-border bg-card/30">
                  <div className="max-w-3xl mx-auto flex gap-2">
                    <Input
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
                      placeholder="Ask about medical research..."
                      className="h-9 text-xs"
                      disabled={loading}
                      data-testid="chat-input"
                    />
                    <Button
                      size="sm"
                      className="h-9 px-3"
                      onClick={sendMessage}
                      disabled={loading || !chatInput.trim()}
                      data-testid="send-btn"
                    >
                      <Send className="w-3.5 h-3.5" />
                    </Button>
                  </div>
                </div>
              </div>

              {/* Citations Panel */}
              {messages.some(m => m.citations?.length > 0) && (
                <div className="w-64 border-l border-border bg-muted/20 p-3 overflow-y-auto">
                  <h3 className="text-xs font-semibold mb-2">Referenced Papers</h3>
                  <div className="space-y-2">
                    {messages
                      .filter(m => m.citations?.length > 0)
                      .flatMap(m => m.citations)
                      .filter((cite, i, arr) => arr.findIndex(c => c.paper_id === cite.paper_id) === i)
                      .slice(0, 10)
                      .map((cite, i) => (
                        <div key={i} className="p-2 rounded bg-card border border-border">
                          <div className="text-[10px] font-medium line-clamp-2">{cite.title}</div>
                          <div className="text-[9px] text-muted-foreground mt-0.5">
                            {cite.authors?.slice(0, 2).join(', ')}
                          </div>
                          <a
                            href={cite.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-[9px] text-primary mt-1"
                          >
                            View <ExternalLink className="w-2.5 h-2.5" />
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
            <div className="h-full p-4 overflow-y-auto" data-testid="search-tab">
              <div className="max-w-3xl mx-auto">
                <h2 className="text-sm font-semibold mb-3">Semantic Search</h2>
                <div className="flex gap-2 mb-4">
                  <Input
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && performSearch()}
                    placeholder="Search papers with natural language..."
                    className="h-9 text-xs"
                    data-testid="search-input"
                  />
                  <Button
                    size="sm"
                    className="h-9"
                    onClick={performSearch}
                    disabled={searchLoading}
                    data-testid="search-btn"
                  >
                    {searchLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Search className="w-3.5 h-3.5" />}
                  </Button>
                </div>

                {searchResults.length > 0 && (
                  <div className="space-y-2">
                    <div className="text-xs text-muted-foreground mb-2">
                      {searchResults.length} results found
                    </div>
                    {searchResults.map((paper, i) => (
                      <div key={i} className="paper-card" data-testid={`search-result-${i}`}>
                        <div className="flex items-start justify-between gap-2">
                          <div className="flex-1 min-w-0">
                            <h3 className="text-xs font-medium line-clamp-2">{paper.title}</h3>
                            <div className="text-[10px] text-muted-foreground mt-0.5">
                              {paper.authors?.slice(0, 3).join(', ')}
                              {paper.authors?.length > 3 && ' et al.'}
                            </div>
                            <p className="text-[10px] text-muted-foreground mt-1 line-clamp-2">
                              {paper.abstract}
                            </p>
                            <div className="flex items-center gap-2 mt-1.5">
                              <Badge variant="outline" className="text-[9px] h-4 px-1">
                                {paper.source}
                              </Badge>
                              {paper.relevance_score && (
                                <span className="text-[9px] text-primary">
                                  {(paper.relevance_score * 100).toFixed(0)}% match
                                </span>
                              )}
                            </div>
                          </div>
                          <Button
                            variant="ghost"
                            size="icon"
                            className="w-7 h-7 flex-shrink-0"
                            onClick={() => savePaper(paper.paper_id)}
                          >
                            <Bookmark className="w-3.5 h-3.5" />
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Library Tab */}
          {activeTab === 'library' && (
            <div className="h-full p-4 overflow-y-auto" data-testid="library-tab">
              <div className="max-w-4xl mx-auto">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-sm font-semibold">Paper Library</h2>
                  <Tabs defaultValue="all">
                    <TabsList className="h-7">
                      <TabsTrigger value="all" className="text-[10px] h-6 px-2">All Papers</TabsTrigger>
                      <TabsTrigger value="saved" className="text-[10px] h-6 px-2">Saved</TabsTrigger>
                    </TabsList>
                  </Tabs>
                </div>

                {papersLoading ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-5 h-5 animate-spin text-primary" />
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                    {papers.map((paper, i) => (
                      <div key={i} className="paper-card" data-testid={`paper-${i}`}>
                        <h3 className="text-xs font-medium line-clamp-2">{paper.title}</h3>
                        <div className="text-[10px] text-muted-foreground mt-0.5">
                          {paper.authors?.slice(0, 2).join(', ')}
                          {paper.authors?.length > 2 && ' et al.'}
                        </div>
                        <p className="text-[10px] text-muted-foreground mt-1 line-clamp-2">
                          {paper.abstract}
                        </p>
                        <div className="flex items-center gap-2 mt-2">
                          <Badge variant="outline" className="text-[9px] h-4 px-1">
                            {paper.source}
                          </Badge>
                          {paper.entities?.drugs?.length > 0 && (
                            <span className="entity-badge entity-badge-drug">
                              {paper.entities.drugs[0]}
                            </span>
                          )}
                          {paper.entities?.diseases?.length > 0 && (
                            <span className="entity-badge entity-badge-disease">
                              {paper.entities.diseases[0]}
                            </span>
                          )}
                        </div>
                        <div className="flex items-center gap-1 mt-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            className="h-6 text-[10px]"
                            onClick={() => savePaper(paper.paper_id)}
                          >
                            <Bookmark className="w-3 h-3 mr-1" />
                            Save
                          </Button>
                          {paper.url && (
                            <a
                              href={paper.url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 px-2 h-6 text-[10px] text-primary hover:underline"
                            >
                              View <ExternalLink className="w-3 h-3" />
                            </a>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {papers.length === 0 && !papersLoading && (
                  <div className="text-center py-8">
                    <FileText className="w-8 h-8 text-muted-foreground/30 mx-auto mb-2" />
                    <p className="text-xs text-muted-foreground">No papers in library yet. Start by ingesting papers.</p>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Graph Tab */}
          {activeTab === 'graph' && (
            <div className="h-full p-4 overflow-y-auto" data-testid="graph-tab">
              <div className="max-w-4xl mx-auto">
                <h2 className="text-sm font-semibold mb-3">Knowledge Graph Explorer</h2>
                
                {/* Stats */}
                {graphStats && (
                  <div className="grid grid-cols-4 gap-2 mb-4">
                    <div className="p-3 rounded-lg border border-border bg-card">
                      <div className="text-lg font-bold text-primary">{graphStats.total_papers || 0}</div>
                      <div className="text-[10px] text-muted-foreground">Papers</div>
                    </div>
                    <div className="p-3 rounded-lg border border-border bg-card">
                      <div className="text-lg font-bold text-primary">{graphStats.total_entities || 0}</div>
                      <div className="text-[10px] text-muted-foreground">Entities</div>
                    </div>
                    <div className="p-3 rounded-lg border border-border bg-card">
                      <div className="text-lg font-bold text-primary">{graphStats.total_relationships || 0}</div>
                      <div className="text-[10px] text-muted-foreground">Relationships</div>
                    </div>
                    <div className="p-3 rounded-lg border border-border bg-card">
                      <div className="text-lg font-bold text-primary">
                        {Object.keys(graphStats.entity_types || {}).length}
                      </div>
                      <div className="text-[10px] text-muted-foreground">Entity Types</div>
                    </div>
                  </div>
                )}

                {/* Search */}
                <div className="flex gap-2 mb-4">
                  <Input
                    value={graphEntity}
                    onChange={(e) => setGraphEntity(e.target.value)}
                    onKeyDown={(e) => e.key === 'Enter' && queryGraph()}
                    placeholder="Search entity (e.g., pembrolizumab, melanoma, BRCA1)..."
                    className="h-9 text-xs"
                    data-testid="graph-search-input"
                  />
                  <Button
                    size="sm"
                    className="h-9"
                    onClick={queryGraph}
                    disabled={graphLoading}
                    data-testid="graph-search-btn"
                  >
                    {graphLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <GitBranch className="w-3.5 h-3.5" />}
                  </Button>
                </div>

                {/* Graph Results */}
                {graphData && (
                  <div className="space-y-4">
                    {graphData.entity && (
                      <div className="p-4 rounded-lg border border-border bg-card">
                        <div className="flex items-center gap-2 mb-2">
                          <span className={`entity-badge entity-badge-${graphData.entity.entity_type}`}>
                            {graphData.entity.entity_type}
                          </span>
                          <span className="text-sm font-semibold">{graphData.entity.name}</span>
                        </div>
                        <div className="text-[10px] text-muted-foreground">
                          Found in {graphData.entity.paper_ids?.length || 0} papers
                        </div>
                      </div>
                    )}

                    {graphData.relationships?.length > 0 && (
                      <div>
                        <h3 className="text-xs font-semibold mb-2">Relationships ({graphData.relationships.length})</h3>
                        <div className="space-y-1">
                          {graphData.relationships.map((rel, i) => (
                            <div key={i} className="flex items-center gap-2 p-2 rounded bg-muted/30 text-xs">
                              <span className={`entity-badge entity-badge-${rel.source_type}`}>
                                {rel.source_name}
                              </span>
                              <ChevronRight className="w-3 h-3 text-muted-foreground" />
                              <span className="text-[10px] text-muted-foreground">{rel.relationship_type}</span>
                              <ChevronRight className="w-3 h-3 text-muted-foreground" />
                              <span className={`entity-badge entity-badge-${rel.target_type}`}>
                                {rel.target_name}
                              </span>
                              <span className="text-[9px] text-muted-foreground ml-auto">
                                {rel.evidence_count || 1} evidence
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {graphData.connected_entities?.length > 0 && (
                      <div>
                        <h3 className="text-xs font-semibold mb-2">Connected Entities ({graphData.connected_entities.length})</h3>
                        <div className="flex flex-wrap gap-1">
                          {graphData.connected_entities.map((ent, i) => (
                            <button
                              key={i}
                              onClick={() => setGraphEntity(ent.name)}
                              className={`entity-badge entity-badge-${ent.entity_type} cursor-pointer hover:opacity-80`}
                            >
                              {ent.name}
                            </button>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Ingest Tab */}
          {activeTab === 'ingest' && (
            <div className="h-full p-4 overflow-y-auto" data-testid="ingest-tab">
              <div className="max-w-2xl mx-auto">
                <h2 className="text-sm font-semibold mb-3">Ingest Research Papers</h2>
                <p className="text-xs text-muted-foreground mb-4">
                  Import papers from PubMed, bioRxiv, or medRxiv into your knowledge base.
                </p>

                <div className="space-y-3">
                  <div>
                    <label className="text-[10px] font-medium mb-1 block">Data Source</label>
                    <Select value={ingestSource} onValueChange={setIngestSource}>
                      <SelectTrigger className="h-9 text-xs" data-testid="ingest-source-select">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="pubmed" className="text-xs">PubMed</SelectItem>
                        <SelectItem value="biorxiv" className="text-xs">bioRxiv</SelectItem>
                        <SelectItem value="medrxiv" className="text-xs">medRxiv</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>

                  <div>
                    <label className="text-[10px] font-medium mb-1 block">Search Query</label>
                    <Input
                      value={ingestQuery}
                      onChange={(e) => setIngestQuery(e.target.value)}
                      placeholder="e.g., KRAS lung cancer, pembrolizumab melanoma..."
                      className="h-9 text-xs"
                      data-testid="ingest-query-input"
                    />
                  </div>

                  <Button
                    className="w-full h-9 text-xs"
                    onClick={ingestPapers}
                    disabled={ingestLoading || !ingestQuery.trim()}
                    data-testid="ingest-btn"
                  >
                    {ingestLoading ? (
                      <>
                        <Loader2 className="w-3.5 h-3.5 animate-spin mr-2" />
                        Ingesting Papers...
                      </>
                    ) : (
                      <>
                        <Download className="w-3.5 h-3.5 mr-2" />
                        Ingest Papers
                      </>
                    )}
                  </Button>

                  {ingestResult && (
                    <div className={`p-3 rounded-lg ${ingestResult.error ? 'bg-destructive/10 border border-destructive/30' : 'bg-primary/10 border border-primary/30'}`}>
                      {ingestResult.error ? (
                        <div className="text-xs text-destructive">{ingestResult.error}</div>
                      ) : (
                        <div className="text-xs">
                          <div className="font-medium text-primary">{ingestResult.message}</div>
                          <div className="text-muted-foreground mt-1">
                            Found {ingestResult.total_found} papers, ingested {ingestResult.ingested} new papers
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {/* Quick Ingest Suggestions */}
                <div className="mt-6">
                  <h3 className="text-xs font-semibold mb-2">Quick Ingest Suggestions</h3>
                  <div className="flex flex-wrap gap-1.5">
                    {[
                      'cancer immunotherapy',
                      'CRISPR gene editing',
                      'COVID-19 treatment',
                      'Alzheimer disease',
                      'diabetes insulin'
                    ].map((query, i) => (
                      <button
                        key={i}
                        onClick={() => setIngestQuery(query)}
                        className="px-2 py-1 text-[10px] bg-muted rounded hover:bg-muted/80 transition-colors"
                      >
                        {query}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default Dashboard;
