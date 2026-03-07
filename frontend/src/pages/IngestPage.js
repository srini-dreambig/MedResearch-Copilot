import React, { useState, useCallback } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Progress } from '@/components/ui/progress';
import { Loader2, Database, Download } from 'lucide-react';

const IngestPage = () => {
  const { API, loadGraphStats } = useDashboard();
  const [ingestQuery, setIngestQuery] = useState('');
  const [ingestSource, setIngestSource] = useState('pubmed');
  const [ingestLoading, setIngestLoading] = useState(false);
  const [ingestResult, setIngestResult] = useState(null);
  const [ingestAllLoading, setIngestAllLoading] = useState(false);
  const [ingestAllResult, setIngestAllResult] = useState(null);
  const [pipelineStatus, setPipelineStatus] = useState(null);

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
          results: status.results, total_ingested: status.total_ingested, total_found: status.total_found
        });
        loadGraphStats();
      }
    } catch (error) { setIngestAllLoading(false); }
  }, [API, loadGraphStats]);

  const ingestAllSources = async () => {
    setIngestAllLoading(true); setIngestAllResult(null);
    try {
      await axios.post(`${API}/pipeline/ingest-all`, {}, { withCredentials: true });
      pollPipelineStatus();
    } catch (error) {
      setIngestAllResult({ message: 'Failed to start pipeline' });
      setIngestAllLoading(false);
    }
  };

  const ingestPapers = async () => {
    if (!ingestQuery.trim()) return;
    setIngestLoading(true); setIngestResult(null);
    try {
      const response = await axios.post(`${API}/papers/ingest`, { query: ingestQuery, source: ingestSource, max_results: 50 }, { withCredentials: true });
      setIngestResult(response.data);
      loadGraphStats();
    } catch (error) { setIngestResult({ error: 'Ingestion failed' }); }
    finally { setIngestLoading(false); }
  };

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="ingest-tab">
      <div className="max-w-xl">
        <div className="p-4 rounded-lg border-2 border-primary/30 bg-primary/5 mb-4">
          <h3 className="text-[11px] font-semibold mb-1 flex items-center gap-2">
            <Database className="w-4 h-4 text-primary" />Ingest All Sources (5-Layer Pipeline)
          </h3>
          <p className="text-[9px] text-muted-foreground mb-3">Fetch from PubMed, PMC, bioRxiv, medRxiv, and ClinicalTrials.gov with NLP processing.</p>
          <Button className="w-full h-9 text-[11px]" onClick={ingestAllSources} disabled={ingestAllLoading} data-testid="ingest-all-btn">
            {ingestAllLoading ? <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" />Running Full Pipeline...</> : <><Database className="w-3.5 h-3.5 mr-1" />Run Full Ingestion Pipeline</>}
          </Button>
          {pipelineStatus?.running && (
            <div className="mt-3 p-3 rounded bg-card border border-primary/30">
              <div className="flex items-center gap-2 mb-2"><Loader2 className="w-3 h-3 animate-spin text-primary" /><span className="text-[10px] font-medium">Processing: {pipelineStatus.current_query}</span></div>
              <Progress value={(pipelineStatus.progress / Math.max(pipelineStatus.total_queries, 1)) * 100} className="h-1.5 mb-2" />
              <div className="text-[9px] text-muted-foreground">
                {pipelineStatus.progress}/{pipelineStatus.total_queries} queries | Ingested: {Object.values(pipelineStatus.results || {}).reduce((s, r) => s + (r.ingested || 0), 0)} papers
              </div>
            </div>
          )}
          {ingestAllResult && !pipelineStatus?.running && (
            <div className="mt-3 p-2 rounded bg-card border border-border">
              <div className="text-[10px] font-medium text-primary mb-1">{ingestAllResult.message}</div>
              <div className="grid grid-cols-5 gap-1 text-[9px]">
                {Object.entries(ingestAllResult.results || {}).map(([source, data]) => (
                  <div key={source} className="text-center p-1 bg-muted/30 rounded"><div className="font-medium capitalize">{source}</div><div className="text-muted-foreground">{data.ingested}/{data.found}</div></div>
                ))}
              </div>
            </div>
          )}
        </div>
        <div className="text-[9px] text-muted-foreground text-center mb-3">-- or ingest by query --</div>
        <div className="space-y-2">
          <div>
            <label className="text-[9px] font-medium mb-1 block">Data Source</label>
            <Select value={ingestSource} onValueChange={setIngestSource}>
              <SelectTrigger className="h-8 text-[11px]" data-testid="ingest-source-select"><SelectValue /></SelectTrigger>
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
            <Input value={ingestQuery} onChange={(e) => setIngestQuery(e.target.value)}
              placeholder="e.g., KRAS lung cancer, pembrolizumab melanoma..." className="h-8 text-[11px]" data-testid="ingest-query-input" />
          </div>
          <Button className="w-full h-8 text-[11px]" onClick={ingestPapers} disabled={ingestLoading || !ingestQuery.trim()} data-testid="ingest-btn">
            {ingestLoading ? <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" />Ingesting...</> : <><Download className="w-3.5 h-3.5 mr-1" />Ingest Papers</>}
          </Button>
          {ingestResult && (
            <div className={`p-2 rounded-lg text-[10px] ${ingestResult.error ? 'bg-destructive/10 border border-destructive/30 text-destructive' : 'bg-primary/10 border border-primary/30'}`}>
              {ingestResult.error || <><span className="font-medium text-primary">{ingestResult.message}</span><br />Found {ingestResult.total_found}, ingested {ingestResult.ingested} new</>}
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
  );
};

export default IngestPage;
