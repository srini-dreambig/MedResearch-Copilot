import React, { useState, useEffect } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  FolderOpen, Plus, Trash2, Users, MessageSquare, BookOpen, ExternalLink,
  Loader2, ChevronRight, StickyNote, Send, UserPlus, ArrowLeft, Tag
} from 'lucide-react';

const WorkspacePage = () => {
  const { API } = useDashboard();
  const [workspaces, setWorkspaces] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeWorkspace, setActiveWorkspace] = useState(null);
  const [wsDetail, setWsDetail] = useState(null);
  const [newWsName, setNewWsName] = useState('');
  const [newWsDesc, setNewWsDesc] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('editor');
  const [commentText, setCommentText] = useState('');
  const [annotationText, setAnnotationText] = useState('');
  const [annotationPaper, setAnnotationPaper] = useState(null);
  const [annotationTags, setAnnotationTags] = useState('');
  const [addPaperId, setAddPaperId] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);

  useEffect(() => { loadWorkspaces(); }, []);

  const loadWorkspaces = async () => {
    setLoading(true);
    try {
      const resp = await axios.get(`${API}/workspace/list`, { withCredentials: true });
      setWorkspaces(resp.data.workspaces || []);
    } catch (e) { console.error(e); }
    finally { setLoading(false); }
  };

  const createWorkspace = async () => {
    if (!newWsName.trim()) return;
    try {
      await axios.post(`${API}/workspace/create`, { name: newWsName, description: newWsDesc }, { withCredentials: true });
      setNewWsName(''); setNewWsDesc(''); loadWorkspaces();
    } catch (e) { console.error(e); }
  };

  const openWorkspace = async (wsId) => {
    try {
      const resp = await axios.get(`${API}/workspace/${wsId}`, { withCredentials: true });
      setActiveWorkspace(wsId);
      setWsDetail(resp.data);
    } catch (e) { console.error(e); }
  };

  const deleteWorkspace = async (wsId) => {
    try { await axios.delete(`${API}/workspace/${wsId}`, { withCredentials: true }); setActiveWorkspace(null); setWsDetail(null); loadWorkspaces(); } catch (e) { console.error(e); }
  };

  const searchPapersToAdd = async () => {
    if (!searchQuery.trim()) return;
    try {
      const resp = await axios.post(`${API}/search/semantic`, { query: searchQuery, max_results: 10 }, { withCredentials: true });
      setSearchResults(resp.data.papers || []);
    } catch (e) { console.error(e); }
  };

  const addPaperToWorkspace = async (paperId) => {
    try {
      await axios.post(`${API}/workspace/${activeWorkspace}/add-paper?paper_id=${paperId}`, {}, { withCredentials: true });
      openWorkspace(activeWorkspace);
      setSearchResults([]);
      setSearchQuery('');
    } catch (e) { console.error(e); }
  };

  const removePaper = async (paperId) => {
    try {
      await axios.delete(`${API}/workspace/${activeWorkspace}/remove-paper/${paperId}`, { withCredentials: true });
      openWorkspace(activeWorkspace);
    } catch (e) { console.error(e); }
  };

  const inviteCollaborator = async () => {
    if (!inviteEmail.trim()) return;
    try {
      await axios.post(`${API}/workspace/${activeWorkspace}/invite`, { workspace_id: activeWorkspace, email: inviteEmail, role: inviteRole }, { withCredentials: true });
      setInviteEmail(''); openWorkspace(activeWorkspace);
    } catch (e) { console.error(e); }
  };

  const postComment = async () => {
    if (!commentText.trim()) return;
    try {
      await axios.post(`${API}/workspace/comment`, { workspace_id: activeWorkspace, content: commentText }, { withCredentials: true });
      setCommentText(''); openWorkspace(activeWorkspace);
    } catch (e) { console.error(e); }
  };

  const createAnnotation = async (paperId) => {
    if (!annotationText.trim()) return;
    try {
      const tags = annotationTags.split(',').map(t => t.trim()).filter(Boolean);
      await axios.post(`${API}/workspace/${activeWorkspace}/annotate`, { paper_id: paperId, content: annotationText, tags }, { withCredentials: true });
      setAnnotationText(''); setAnnotationTags(''); setAnnotationPaper(null); openWorkspace(activeWorkspace);
    } catch (e) { console.error(e); }
  };

  // Workspace List View
  if (!activeWorkspace) {
    return (
      <div className="h-full px-4 py-3 overflow-y-auto" data-testid="workspace-tab">
        <div className="max-w-3xl">
          <div className="p-3 rounded-lg border border-border bg-card mb-4">
            <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><FolderOpen className="w-3.5 h-3.5 text-primary" />Create Workspace</h3>
            <div className="grid grid-cols-4 gap-2">
              <Input value={newWsName} onChange={(e) => setNewWsName(e.target.value)} placeholder="Workspace name..." className="h-8 text-[11px]" data-testid="ws-name-input" />
              <Input value={newWsDesc} onChange={(e) => setNewWsDesc(e.target.value)} placeholder="Description (optional)..." className="h-8 text-[11px] col-span-2" />
              <Button size="sm" className="h-8" onClick={createWorkspace} disabled={!newWsName.trim()} data-testid="create-ws-btn"><Plus className="w-3 h-3 mr-1" />Create</Button>
            </div>
          </div>
          {loading ? (
            <div className="flex items-center justify-center py-8"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
          ) : workspaces.length > 0 ? (
            <div className="grid grid-cols-2 gap-2">
              {workspaces.map((ws) => (
                <div key={ws.workspace_id} className="p-3 rounded-lg border border-border bg-card hover:border-primary/30 cursor-pointer transition-colors"
                  onClick={() => openWorkspace(ws.workspace_id)} data-testid={`ws-${ws.workspace_id}`}>
                  <div className="flex items-start justify-between">
                    <div>
                      <h4 className="text-[11px] font-medium">{ws.name}</h4>
                      {ws.description && <p className="text-[9px] text-muted-foreground mt-0.5">{ws.description}</p>}
                      <div className="flex items-center gap-3 mt-2 text-[8px] text-muted-foreground">
                        <span className="flex items-center gap-1"><BookOpen className="w-2.5 h-2.5" />{ws.paper_ids?.length || 0} papers</span>
                        <span className="flex items-center gap-1"><Users className="w-2.5 h-2.5" />{ws.collaborators?.length || 0} collaborators</span>
                      </div>
                    </div>
                    {ws.is_shared && <Badge variant="outline" className="text-[8px] h-4 px-1">Shared</Badge>}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <FolderOpen className="w-8 h-8 text-muted-foreground/30 mx-auto mb-2" />
              <p className="text-[10px] text-muted-foreground">No workspaces yet. Create one to organize your research.</p>
            </div>
          )}
        </div>
      </div>
    );
  }

  // Workspace Detail View
  return (
    <div className="h-full flex" data-testid="workspace-detail">
      <div className="flex-1 px-4 py-3 overflow-y-auto">
        <div className="flex items-center gap-2 mb-3">
          <Button variant="ghost" size="sm" className="h-7 text-[10px]" onClick={() => { setActiveWorkspace(null); setWsDetail(null); }} data-testid="ws-back-btn">
            <ArrowLeft className="w-3 h-3 mr-1" />Back
          </Button>
          <h2 className="text-[11px] font-semibold flex-1">{wsDetail?.workspace?.name}</h2>
          <Button variant="ghost" size="sm" className="h-7 text-[10px] text-destructive" onClick={() => deleteWorkspace(activeWorkspace)}>
            <Trash2 className="w-3 h-3 mr-1" />Delete
          </Button>
        </div>

        {/* Add Paper Search */}
        <div className="p-3 rounded-lg border border-border bg-card mb-3">
          <h3 className="text-[10px] font-semibold mb-2">Add Papers</h3>
          <div className="flex gap-2">
            <Input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && searchPapersToAdd()}
              placeholder="Search papers to add..." className="h-7 text-[10px]" />
            <Button size="sm" className="h-7 text-[9px]" onClick={searchPapersToAdd}>Search</Button>
          </div>
          {searchResults.length > 0 && (
            <div className="mt-2 space-y-1 max-h-40 overflow-y-auto">
              {searchResults.map((paper) => (
                <div key={paper.paper_id} className="flex items-center gap-2 p-1.5 rounded bg-muted/30 text-[9px]">
                  <span className="flex-1 truncate">{paper.title}</span>
                  <Button size="sm" variant="ghost" className="h-5 text-[8px] px-1" onClick={() => addPaperToWorkspace(paper.paper_id)}>
                    <Plus className="w-2.5 h-2.5" />
                  </Button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Papers in Workspace */}
        {wsDetail?.papers?.length > 0 ? (
          <div className="space-y-2">
            {wsDetail.papers.map((paper) => (
              <div key={paper.paper_id} className="p-3 rounded-lg border border-border bg-card">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1">
                    <h4 className="text-[11px] font-medium line-clamp-2">{paper.title}</h4>
                    <div className="text-[9px] text-muted-foreground mt-0.5">{paper.authors?.slice(0, 3).join(', ')}</div>
                    <div className="flex items-center gap-2 mt-1">
                      <Badge variant="outline" className="text-[8px] h-4 px-1">{paper.source}</Badge>
                      {paper.evidence_score != null && <span className="text-[8px] text-green-600">Evidence: {(paper.evidence_score * 100).toFixed(0)}%</span>}
                    </div>
                  </div>
                  <div className="flex gap-1">
                    <Button variant="ghost" size="icon" className="w-6 h-6" onClick={() => setAnnotationPaper(annotationPaper === paper.paper_id ? null : paper.paper_id)}>
                      <StickyNote className="w-3 h-3" />
                    </Button>
                    <Button variant="ghost" size="icon" className="w-6 h-6 text-destructive" onClick={() => removePaper(paper.paper_id)}>
                      <Trash2 className="w-3 h-3" />
                    </Button>
                  </div>
                </div>
                {/* Annotations */}
                {paper.annotations?.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-border/50 space-y-1">
                    {paper.annotations.map((ann) => (
                      <div key={ann.annotation_id} className="p-1.5 rounded bg-amber-500/5 border border-amber-500/20">
                        <div className="text-[9px]">{ann.content}</div>
                        <div className="text-[8px] text-muted-foreground mt-0.5">{ann.user_name} {ann.tags?.length > 0 && `| ${ann.tags.join(', ')}`}</div>
                      </div>
                    ))}
                  </div>
                )}
                {/* Annotation Form */}
                {annotationPaper === paper.paper_id && (
                  <div className="mt-2 pt-2 border-t border-border/50 space-y-1">
                    <Input value={annotationText} onChange={(e) => setAnnotationText(e.target.value)}
                      placeholder="Add annotation..." className="h-7 text-[10px]" />
                    <div className="flex gap-2">
                      <Input value={annotationTags} onChange={(e) => setAnnotationTags(e.target.value)}
                        placeholder="Tags (comma-separated)..." className="h-7 text-[10px] flex-1" />
                      <Button size="sm" className="h-7 text-[9px]" onClick={() => createAnnotation(paper.paper_id)}>
                        <Tag className="w-2.5 h-2.5 mr-1" />Add Note
                      </Button>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-8">
            <BookOpen className="w-6 h-6 text-muted-foreground/30 mx-auto mb-2" />
            <p className="text-[9px] text-muted-foreground">No papers yet. Search above to add papers.</p>
          </div>
        )}
      </div>

      {/* Right Panel: Collaboration */}
      <div className="w-64 border-l border-border bg-muted/20 p-3 flex flex-col overflow-hidden">
        {/* Collaborators */}
        <div className="mb-3">
          <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><Users className="w-3 h-3 text-primary" />Collaborators</h3>
          <div className="space-y-1 mb-2">
            {wsDetail?.workspace?.collaborators?.map((c, i) => (
              <div key={i} className="flex items-center gap-2 p-1 rounded bg-card text-[9px]">
                <div className="w-5 h-5 rounded-full bg-primary/20 flex items-center justify-center text-[8px] font-medium text-primary">{c.name?.charAt(0)}</div>
                <span className="flex-1 truncate">{c.name}</span>
                <Badge variant="outline" className="text-[7px] h-3 px-1">{c.role}</Badge>
              </div>
            ))}
          </div>
          <div className="flex gap-1">
            <Input value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)}
              placeholder="Email..." className="h-6 text-[9px] flex-1" />
            <Button size="sm" className="h-6 text-[8px] px-2" onClick={inviteCollaborator}><UserPlus className="w-2.5 h-2.5" /></Button>
          </div>
        </div>

        {/* Comments */}
        <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><MessageSquare className="w-3 h-3 text-primary" />Discussion</h3>
        <ScrollArea className="flex-1 mb-2">
          <div className="space-y-2">
            {wsDetail?.comments?.map((comment) => (
              <div key={comment.comment_id} className="p-2 rounded bg-card border border-border">
                <div className="flex items-center gap-1.5 mb-1">
                  <div className="w-4 h-4 rounded-full bg-primary/20 flex items-center justify-center text-[7px] font-medium text-primary">{comment.user_name?.charAt(0)}</div>
                  <span className="text-[9px] font-medium">{comment.user_name}</span>
                  <span className="text-[7px] text-muted-foreground ml-auto">{new Date(comment.created_at).toLocaleDateString()}</span>
                </div>
                <p className="text-[9px] text-muted-foreground">{comment.content}</p>
              </div>
            ))}
          </div>
        </ScrollArea>
        <div className="flex gap-1">
          <Input value={commentText} onChange={(e) => setCommentText(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && postComment()}
            placeholder="Comment..." className="h-7 text-[9px]" data-testid="ws-comment-input" />
          <Button size="sm" className="h-7 px-2" onClick={postComment}><Send className="w-3 h-3" /></Button>
        </div>
      </div>
    </div>
  );
};

export default WorkspacePage;
