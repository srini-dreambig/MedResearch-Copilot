import React, { useState, useRef, useEffect, useCallback } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Microscope, Send, ExternalLink, Loader2, MessageSquare, Trash2, Plus } from 'lucide-react';

const ChatPage = () => {
  const { API, selectedModel, selectedProvider } = useDashboard();
  const [chatInput, setChatInput] = useState('');
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [agentStatus, setAgentStatus] = useState('');
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [chatSessions, setChatSessions] = useState([]);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    loadChatSessions();
    createNewSession();
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent]);

  const loadChatSessions = async () => {
    try {
      const response = await axios.get(`${API}/chat/sessions`);
      setChatSessions(response.data.sessions || []);
    } catch (error) { console.error(error); }
  };

  const createNewSession = () => {
    setCurrentSessionId(`session_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`);
    setMessages([]);
    setStreamingContent('');
  };

  const loadChatHistory = async (sessionId) => {
    try {
      const response = await axios.get(`${API}/chat/history/${sessionId}`);
      setMessages(response.data.messages || []);
      setCurrentSessionId(sessionId);
    } catch (error) { console.error(error); }
  };

  const deleteSession = async (sessionId) => {
    try {
      await axios.delete(`${API}/chat/session/${sessionId}`);
      loadChatSessions();
      if (currentSessionId === sessionId) createNewSession();
    } catch (error) { console.error(error); }
  };

  const sendMessage = async () => {
    if (!chatInput.trim() || loading) return;
    const userMsg = chatInput.trim();
    setChatInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setLoading(true);
    setStreamingContent('');
    setAgentStatus('');

    try {
      const response = await fetch(`${API}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${localStorage.getItem('auth_token')}` },
        body: JSON.stringify({ message: userMsg, session_id: currentSessionId, model: selectedModel, provider: selectedProvider })
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let accumulated = '', citations = [], agentsUsed = [], modelUsed = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const text = decoder.decode(value, { stream: true });
        for (const line of text.split('\n')) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));
              if (data.type === 'content') { accumulated += data.data; setStreamingContent(accumulated); setAgentStatus(''); }
              else if (data.type === 'citations') citations = data.data;
              else if (data.type === 'agents') agentsUsed = data.data;
              else if (data.type === 'status') setAgentStatus(data.data);
              else if (data.type === 'agent_start') setAgentStatus(`${data.data.name} analyzing...`);
              else if (data.type === 'agent_done') setAgentStatus(`${data.data.name} complete`);
              else if (data.type === 'done') { modelUsed = data.model_used; agentsUsed = data.agents_used || agentsUsed; }
            } catch (e) {}
          }
        }
      }

      setStreamingContent('');
      setAgentStatus('');
      setMessages(prev => [...prev, { role: 'assistant', content: accumulated, citations, model_used: modelUsed, agents_used: agentsUsed }]);
      loadChatSessions();
    } catch (error) {
      try {
        const response = await axios.post(`${API}/chat/message`, {
          message: userMsg, session_id: currentSessionId, model: selectedModel, provider: selectedProvider
        });
        setMessages(prev => [...prev, {
          role: 'assistant', content: response.data.response, citations: response.data.citations,
          model_used: response.data.model_used, agents_used: response.data.agents_used
        }]);
      } catch (e) {
        setMessages(prev => [...prev, { role: 'assistant', content: 'Error processing request.' }]);
      }
    } finally { setLoading(false); }
  };

  return (
    <div className="h-full flex" data-testid="chat-tab">
      <div className="flex-1 flex flex-col">
        <ScrollArea className="flex-1 px-4 py-3">
          {messages.length === 0 && !streamingContent ? (
            <div className="h-full flex items-center justify-center" data-testid="chat-empty">
              <div className="text-center max-w-md">
                <Microscope className="w-8 h-8 text-primary/30 mx-auto mb-2" />
                <h2 className="text-sm font-semibold mb-1">Start a Research Conversation</h2>
                <p className="text-[10px] text-muted-foreground">Ask about medical research, drug mechanisms, disease pathways, or clinical outcomes.</p>
                <div className="mt-3 flex flex-wrap gap-1 justify-center">
                  {['Biomarkers for pembrolizumab response', 'KRAS mutations in lung cancer', 'COVID-19 vaccine efficacy'].map((q, i) => (
                    <button key={i} onClick={() => setChatInput(q)} className="px-2 py-1 text-[9px] bg-muted rounded hover:bg-muted/80 transition-colors">{q}</button>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-3 max-w-4xl pb-4">
              {messages.map((msg, i) => (
                <div key={i} className={`animate-fadeIn ${msg.role === 'user' ? 'ml-12' : 'mr-12'}`} data-testid={`message-${i}`}>
                  <div className={`p-3 rounded-lg ${msg.role === 'user' ? 'message-user' : 'message-assistant'}`}>
                    <div className="text-[11px] whitespace-pre-wrap">{msg.content}</div>
                    {msg.agents_used?.length > 0 && (
                      <div className="mt-1 flex flex-wrap gap-1">
                        {msg.agents_used.map((a, j) => (
                          <span key={j} className="px-1.5 py-0.5 text-[8px] rounded bg-primary/10 text-primary border border-primary/20">{a.name || a.key}</span>
                        ))}
                      </div>
                    )}
                    {msg.citations?.length > 0 && (
                      <div className="mt-2 pt-2 border-t border-border/50">
                        <div className="text-[9px] text-muted-foreground mb-1">Citations:</div>
                        <div className="flex flex-wrap gap-1">
                          {msg.citations.map((cite, j) => (
                            <a key={j} href={cite.url} target="_blank" rel="noopener noreferrer" className="citation-link" title={cite.title}>{j + 1}</a>
                          ))}
                        </div>
                      </div>
                    )}
                    {msg.model_used && <div className="mt-1 text-[9px] text-muted-foreground">{msg.model_used}</div>}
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
                    {agentStatus ? (
                      <div className="flex items-center gap-2">
                        <Loader2 className="w-3 h-3 animate-spin text-primary" />
                        <span className="text-[10px] text-muted-foreground">{agentStatus}</span>
                      </div>
                    ) : (
                      <div className="loading-dots"><span></span><span></span><span></span></div>
                    )}
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </ScrollArea>
        <div className="px-4 py-3 border-t border-border bg-card/30">
          <div className="max-w-4xl flex gap-2">
            <Input value={chatInput} onChange={(e) => setChatInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && sendMessage()}
              placeholder="Ask about medical research..." className="h-8 text-[11px]" disabled={loading} data-testid="chat-input" />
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
            {messages.filter(m => m.citations?.length > 0).flatMap(m => m.citations)
              .filter((cite, i, arr) => arr.findIndex(c => c.paper_id === cite.paper_id) === i).slice(0, 8)
              .map((cite, i) => (
                <div key={i} className="p-2 rounded bg-card border border-border">
                  <div className="text-[9px] font-medium line-clamp-2">{cite.title}</div>
                  <div className="text-[8px] text-muted-foreground mt-0.5">{cite.authors?.slice(0, 2).join(', ')}</div>
                  {cite.evidence_score != null && <div className="text-[8px] text-primary mt-0.5">Evidence: {(cite.evidence_score * 100).toFixed(0)}%</div>}
                  <a href={cite.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-[8px] text-primary mt-1">
                    View <ExternalLink className="w-2 h-2" />
                  </a>
                </div>
              ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatPage;
