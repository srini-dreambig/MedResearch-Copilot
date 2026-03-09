import React, { useState, useCallback } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Progress } from '@/components/ui/progress';
import { Loader2, Database, Download, Zap, CheckCircle2, AlertCircle } from 'lucide-react';

const IngestPage = () => {
  const { API, loadGraphStats } = useDashboard();
  const [ingestQuery, setIngestQuery] = useState('');
  const [ingestSource, setIngestSource] = useState('pubmed');
  const [ingestLoading, setIngestLoading] = useState(false);
  const [ingestResult, setIngestResult] = useState(null);
  const [pipelineLoading, setPipelineLoading] = useState(false);
  const [pipelineResult, setPipelineResult] = useState(null);
  const [pipelineStatus, setPipelineStatus] = useState(null);

  const pollPipelineStatus = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/pipeline/status`);
      const status = response.data;
      setPipelineStatus(status);
      if (status.running) {
        setTimeout(pollPipelineStatus, 3000);
      } else {
        setPipelineLoading(false);
        setPipelineResult({
          message: status.error || `Pipeline complete: ${status.total_ingested} papers ingested`,
          results: status.results, total_ingested: status.total_ingested, total_found: status.total_found
        });
        loadGraphStats();
      }
    } catch (error) { setPipelineLoading(false); }
  }, [API, loadGraphStats]);

  const startPipeline = async (endpoint) => {
    setPipelineLoading(true); setPipelineResult(null);
    try {
      await axios.post(`${API}/${endpoint}`, {});
      pollPipelineStatus();
    } catch (error) {
      setPipelineResult({ message: 'Failed to start pipeline' });
      setPipelineLoading(false);
    }
  };

  const ingestPapers = async () => {
    if (!ingestQuery.trim()) return;
    setIngestLoading(true); setIngestResult(null);
    try {
      const response = await axios.post(`${API}/papers/ingest`, { query: ingestQuery, source: ingestSource, max_results: 50 });
      setIngestResult(response.data);
      loadGraphStats();
    } catch (error) { setIngestResult({ error: 'Ingestion failed' }); }
    finally { setIngestLoading(false); }
  };

  const progressPercent = pipelineStatus?.running
    ? (pipelineStatus.progress / Math.max(pipelineStatus.total_queries, 1)) * 100
    : 0;

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="ingest-tab">
      <div className="space-y-4">
        {/* Comprehensive One-Time Ingestion */}
        <div className="p-4 rounded-lg border-2 border-amber-500/30 bg-amber-500/5" data-testid="comprehensive-ingest-section">
          <h3 className="text-[11px] font-semibold mb-1 flex items-center gap-2">
            <Zap className="w-4 h-4 text-amber-500" />Comprehensive Data Ingestion (One-Time)
          </h3>
          <p className="text-[9px] text-muted-foreground mb-3">
            Full medical knowledge base: 70+ queries across oncology, neurology, cardiology, infectious disease, genomics, and more.
            Fetches from all 5 sources (PubMed, PMC, bioRxiv, medRxiv, ClinicalTrials.gov). ~10,000+ papers.
          </p>
          <Button
            className="w-full h-9 text-[11px] bg-amber-600 hover:bg-amber-700"
            onClick={() => startPipeline('pipeline/ingest-comprehensive')}
            disabled={pipelineLoading}
            data-testid="comprehensive-ingest-btn"
          >
            {pipelineLoading ? (
              <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" />Running Comprehensive Pipeline...</>
            ) : (
              <><Zap className="w-3.5 h-3.5 mr-1" />Run Comprehensive Ingestion</>
            )}
          </Button>
        </div>

        {/* Standard Pipeline */}
        <div className="p-4 rounded-lg border-2 border-primary/30 bg-primary/5" data-testid="standard-ingest-section">
          <h3 className="text-[11px] font-semibold mb-1 flex items-center gap-2">
            <Database className="w-4 h-4 text-primary" />Quick Pipeline (7 Core Topics)
          </h3>
          <p className="text-[9px] text-muted-foreground mb-3">Fetch from all 5 sources with core medical queries.</p>
          <Button
            className="w-full h-9 text-[11px]"
            onClick={() => startPipeline('pipeline/ingest-all')}
            disabled={pipelineLoading}
            data-testid="ingest-all-btn"
          >
            {pipelineLoading ? (
              <><Loader2 className="w-3.5 h-3.5 animate-spin mr-1" />Running Pipeline...</>
            ) : (
              <><Database className="w-3.5 h-3.5 mr-1" />Run Quick Pipeline</>
            )}
          </Button>
        </div>

        {/* Pipeline Status */}
        {pipelineStatus?.running && (
          <div className="p-3 rounded-lg bg-card border border-primary/30" data-testid="pipeline-status">
            <div className="flex items-center gap-2 mb-2">
              <Loader2 className="w-3 h-3 animate-spin text-primary" />
              <span className="text-[10px] font-medium">Processing: {pipelineStatus.current_query}</span>
            </div>
            <Progress value={progressPercent} className="h-1.5 mb-2" />
            <div className="text-[9px] text-muted-foreground flex justify-between">
              <span>{pipelineStatus.progress}/{pipelineStatus.total_queries} queries</span>
              <span>
                Ingested: {Object.values(pipelineStatus.results || {}).reduce((s, r) => s + (r.ingested || 0), 0)} papers
              </span>
            </div>
            {/* Per-source breakdown */}
            <div className="grid grid-cols-5 gap-1 mt-2 text-[8px]">
              {Object.entries(pipelineStatus.results || {}).map(([source, data]) => (
                <div key={source} className="text-center p-1 bg-muted/30 rounded">
                  <div className="font-medium capitalize">{source}</div>
                  <div className="text-muted-foreground">{data.ingested}/{data.found}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Pipeline Result */}
        {pipelineResult && !pipelineStatus?.running && (
          <div className="p-3 rounded-lg bg-card border border-border" data-testid="pipeline-result">
            <div className="flex items-center gap-2 mb-2">
              {pipelineResult.total_ingested > 0 ? (
                <CheckCircle2 className="w-4 h-4 text-green-500" />
              ) : (
                <AlertCircle className="w-4 h-4 text-amber-500" />
              )}
              <span className="text-[10px] font-medium text-primary">{pipelineResult.message}</span>
            </div>
            <div className="grid grid-cols-5 gap-1 text-[9px]">
              {Object.entries(pipelineResult.results || {}).map(([source, data]) => (
                <div key={source} className="text-center p-1 bg-muted/30 rounded">
                  <div className="font-medium capitalize">{source}</div>
                  <div className="text-muted-foreground">{data.ingested}/{data.found}</div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Divider */}
        <div className="text-[9px] text-muted-foreground text-center">-- or ingest by query --</div>

        {/* Single Source Ingestion */}
        <div className="space-y-2" data-testid="single-ingest-section">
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
            <div className={`p-2 rounded-lg text-[10px] ${ingestResult.error ? 'bg-destructive/10 border border-destructive/30 text-destructive' : 'bg-primary/10 border border-primary/30'}`} data-testid="ingest-result">
              {ingestResult.error || (
                <>
                  <span className="font-medium text-primary">{ingestResult.message}</span><br />
                  Found {ingestResult.total_found}, ingested {ingestResult.ingested} new, embedded {ingestResult.embedded} to ChromaDB
                </>
              )}
            </div>
          )}
        </div>

        {/* Quick Suggestions */}
        <div>
          <h3 className="text-[10px] font-semibold mb-2">Quick Suggestions</h3>
          <div className="flex flex-wrap gap-1" data-testid="quick-suggestions">
            {['cancer immunotherapy', 'CRISPR gene editing', 'COVID-19 treatment', 'Alzheimer disease', 'diabetes insulin', 'BRCA breast cancer', 'CAR-T therapy'].map((q, i) => (
              <button key={i} onClick={() => setIngestQuery(q)} className="px-2 py-1 text-[9px] bg-muted rounded hover:bg-muted/80 transition-colors">{q}</button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default IngestPage;
