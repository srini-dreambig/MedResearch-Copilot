import React, { useState } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Search, Loader2, Bookmark, ExternalLink } from 'lucide-react';

const SearchPage = () => {
  const { API } = useDashboard();
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);

  const performSearch = async () => {
    if (!searchQuery.trim()) return;
    setSearchLoading(true);
    try {
      const response = await axios.post(`${API}/search/semantic`, { query: searchQuery, max_results: 20 }, { withCredentials: true });
      setSearchResults(response.data.papers || []);
    } catch (error) { console.error(error); }
    finally { setSearchLoading(false); }
  };

  const savePaper = async (paperId) => {
    try { await axios.post(`${API}/papers/save`, { paper_id: paperId }, { withCredentials: true }); } catch (e) { console.error(e); }
  };

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="search-tab">
      <div className="flex gap-2 mb-3">
        <Input value={searchQuery} onChange={(e) => setSearchQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && performSearch()}
          placeholder="Search papers with natural language..." className="h-8 text-[11px]" data-testid="search-input" />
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
                  <div className="text-[9px] text-muted-foreground mt-0.5">{paper.authors?.slice(0, 3).join(', ')}{paper.authors?.length > 3 && ' et al.'}</div>
                  <p className="text-[9px] text-muted-foreground mt-1 line-clamp-2">{paper.abstract}</p>
                  <div className="flex items-center gap-2 mt-1.5">
                    <Badge variant="outline" className="text-[8px] h-4 px-1">{paper.source}</Badge>
                    {paper.relevance_score && <span className="text-[8px] text-primary">{(paper.relevance_score * 100).toFixed(0)}% match</span>}
                    {paper.evidence_score != null && <span className="text-[8px] text-green-600">Evidence: {(paper.evidence_score * 100).toFixed(0)}%</span>}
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
  );
};

export default SearchPage;
