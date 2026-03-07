import React, { useState, useEffect } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Loader2, FileText, Bookmark, ExternalLink } from 'lucide-react';

const LibraryPage = () => {
  const { API } = useDashboard();
  const [papers, setPapers] = useState([]);
  const [savedPapers, setSavedPapers] = useState([]);
  const [papersLoading, setPapersLoading] = useState(false);
  const [activeView, setActiveView] = useState('all');

  useEffect(() => { loadPapers(); }, []);

  const loadPapers = async () => {
    setPapersLoading(true);
    try {
      const response = await axios.get(`${API}/papers?limit=50`, { withCredentials: true });
      setPapers(response.data.papers || []);
      const savedResp = await axios.get(`${API}/papers/saved/list`, { withCredentials: true });
      setSavedPapers(savedResp.data.papers || []);
    } catch (error) { console.error(error); }
    finally { setPapersLoading(false); }
  };

  const savePaper = async (paperId) => {
    try { await axios.post(`${API}/papers/save`, { paper_id: paperId }, { withCredentials: true }); loadPapers(); } catch (e) { console.error(e); }
  };

  const displayPapers = activeView === 'saved' ? savedPapers : papers;

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="library-tab">
      <div className="flex items-center justify-between mb-3">
        <Tabs value={activeView} onValueChange={setActiveView}>
          <TabsList className="h-7">
            <TabsTrigger value="all" className="text-[9px] h-6 px-2">All Papers ({papers.length})</TabsTrigger>
            <TabsTrigger value="saved" className="text-[9px] h-6 px-2">Saved ({savedPapers.length})</TabsTrigger>
          </TabsList>
        </Tabs>
      </div>
      {papersLoading ? (
        <div className="flex items-center justify-center py-8"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
      ) : displayPapers.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-2">
          {displayPapers.map((paper, i) => (
            <div key={i} className="paper-card" data-testid={`paper-${i}`}>
              <h3 className="text-[11px] font-medium line-clamp-2">{paper.title}</h3>
              <div className="text-[9px] text-muted-foreground mt-0.5">{paper.authors?.slice(0, 2).join(', ')}{paper.authors?.length > 2 && ' et al.'}</div>
              <p className="text-[9px] text-muted-foreground mt-1 line-clamp-2">{paper.abstract}</p>
              <div className="flex items-center gap-1.5 mt-2">
                <Badge variant="outline" className="text-[8px] h-4 px-1">{paper.source}</Badge>
                {paper.evidence_score != null && <span className="text-[8px] text-green-600">Evidence: {(paper.evidence_score * 100).toFixed(0)}%</span>}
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
  );
};

export default LibraryPage;
