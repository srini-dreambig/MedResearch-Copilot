import React, { useState, useEffect } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Loader2, Network, ChevronRight, Shield, AlertTriangle } from 'lucide-react';
import KnowledgeGraphViz from '@/components/KnowledgeGraphViz';

const getEntityColor = (type) => ({
  drugs: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30',
  diseases: 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30',
  genes: 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30',
  biomarkers: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30',
  outcomes: 'bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/30'
}[type] || 'bg-gray-500/10 text-gray-600 border-gray-500/30');

const GraphPage = () => {
  const { API, loadGraphStats, graphStats } = useDashboard();
  const [graphEntity, setGraphEntity] = useState('');
  const [graphData, setGraphData] = useState(null);
  const [graphLoading, setGraphLoading] = useState(false);
  const [evidenceData, setEvidenceData] = useState(null);

  useEffect(() => { loadGraphStats(); }, [loadGraphStats]);

  const queryGraph = async (entity) => {
    const searchEntity = entity || graphEntity;
    if (!searchEntity.trim()) return;
    setGraphLoading(true);
    try {
      const response = await axios.post(`${API}/graph/query`, { entity_name: searchEntity }, { withCredentials: true });
      setGraphData(response.data);
      // Also load evidence analysis
      try {
        const evResp = await axios.get(`${API}/graph/evidence-analysis?entity_name=${encodeURIComponent(searchEntity)}`, { withCredentials: true });
        setEvidenceData(evResp.data);
      } catch (e) { setEvidenceData(null); }
    } catch (error) { console.error(error); }
    finally { setGraphLoading(false); }
  };

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="graph-tab">
      {graphStats && (
        <div className="grid grid-cols-4 gap-2 mb-3">
          {[{ label: 'Papers', value: graphStats.total_papers || 0 }, { label: 'Entities', value: graphStats.total_entities || 0 },
            { label: 'Relationships', value: graphStats.total_relationships || 0 }, { label: 'Types', value: Object.keys(graphStats.entity_types || {}).length }
          ].map((stat, i) => (
            <div key={i} className="p-2 rounded-lg border border-border bg-card">
              <div className="text-lg font-bold text-primary">{stat.value}</div>
              <div className="text-[9px] text-muted-foreground">{stat.label}</div>
            </div>
          ))}
        </div>
      )}
      <div className="flex gap-2 mb-3">
        <Input value={graphEntity} onChange={(e) => setGraphEntity(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && queryGraph()}
          placeholder="Search entity (e.g., pembrolizumab, melanoma)..." className="h-8 text-[11px]" data-testid="graph-search-input" />
        <Button size="sm" className="h-8" onClick={() => queryGraph()} disabled={graphLoading} data-testid="graph-search-btn">
          {graphLoading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Network className="w-3.5 h-3.5" />}
        </Button>
      </div>
      {graphData && (graphData.entity || graphData.relationships?.length > 0) ? (
        <div className="grid grid-cols-3 gap-3">
          <div className="col-span-2">
            <div className="flex items-center gap-2 mb-2">
              <Network className="w-3.5 h-3.5 text-primary" />
              <h3 className="text-[10px] font-semibold">Knowledge Graph</h3>
              <span className="text-[9px] text-muted-foreground ml-auto">Drag nodes to reposition. Scroll to zoom.</span>
            </div>
            <KnowledgeGraphViz data={graphData} onNodeClick={(name) => { setGraphEntity(name); queryGraph(name); }} width={700} height={400} />
          </div>
          <div className="space-y-3">
            {graphData.entity && (
              <div className="p-3 rounded-lg border border-border bg-card">
                <div className="flex items-center gap-2 mb-1">
                  <span className={`entity-badge ${getEntityColor(graphData.entity.entity_type)}`}>{graphData.entity.entity_type}</span>
                  <span className="text-sm font-semibold">{graphData.entity.name}</span>
                </div>
                <div className="text-[9px] text-muted-foreground">Found in {graphData.entity.paper_ids?.length || 0} papers</div>
              </div>
            )}
            {/* Evidence Score Panel */}
            {evidenceData && (
              <div className="p-3 rounded-lg border border-border bg-card">
                <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5">
                  <Shield className="w-3.5 h-3.5 text-green-500" />Evidence Strength
                </h3>
                <div className="text-lg font-bold text-primary mb-1">{(evidenceData.average_evidence_score * 100).toFixed(0)}%</div>
                <div className="flex gap-2 text-[8px]">
                  <span className="text-green-600">Strong: {evidenceData.evidence_distribution?.strong || 0}</span>
                  <span className="text-yellow-600">Moderate: {evidenceData.evidence_distribution?.moderate || 0}</span>
                  <span className="text-red-600">Weak: {evidenceData.evidence_distribution?.weak || 0}</span>
                </div>
                {evidenceData.contradictions?.length > 0 && (
                  <div className="mt-2 pt-2 border-t border-border/50">
                    <div className="flex items-center gap-1 text-[9px] text-amber-600 font-medium mb-1">
                      <AlertTriangle className="w-3 h-3" />Contradictions ({evidenceData.contradictions.length})
                    </div>
                    {evidenceData.contradictions.slice(0, 3).map((c, i) => (
                      <div key={i} className="text-[8px] text-muted-foreground p-1 rounded bg-amber-500/5 mb-0.5">{c.note}</div>
                    ))}
                  </div>
                )}
              </div>
            )}
            {graphData.relationships?.length > 0 && (
              <div className="p-3 rounded-lg border border-border bg-card">
                <h3 className="text-[10px] font-semibold mb-2">Relationships ({graphData.relationships.length})</h3>
                <div className="space-y-1 max-h-48 overflow-y-auto">
                  {graphData.relationships.slice(0, 15).map((rel, i) => (
                    <div key={i} className="flex items-center gap-1 p-1 rounded bg-muted/30 text-[9px]">
                      <span className={`entity-badge ${getEntityColor(rel.source_type)}`}>{rel.source_name?.substring(0, 8)}</span>
                      <ChevronRight className="w-2.5 h-2.5 text-muted-foreground flex-shrink-0" />
                      <span className="text-[8px] text-muted-foreground">{rel.relationship_type}</span>
                      <ChevronRight className="w-2.5 h-2.5 text-muted-foreground flex-shrink-0" />
                      <span className={`entity-badge ${getEntityColor(rel.target_type)}`}>{rel.target_name?.substring(0, 8)}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {graphData.connected_entities?.length > 0 && (
              <div className="p-3 rounded-lg border border-border bg-card">
                <h3 className="text-[10px] font-semibold mb-2">Connected ({graphData.connected_entities.length})</h3>
                <div className="flex flex-wrap gap-1 max-h-32 overflow-y-auto">
                  {graphData.connected_entities.map((ent, i) => (
                    <button key={i} onClick={() => { setGraphEntity(ent.name); queryGraph(ent.name); }}
                      className={`entity-badge ${getEntityColor(ent.entity_type)} cursor-pointer hover:opacity-80`}>{ent.name}</button>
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
          <p className="text-[10px] text-muted-foreground mb-4">Search for an entity to visualize its relationships.</p>
          <div className="flex flex-wrap gap-1.5 justify-center">
            {['pembrolizumab', 'melanoma', 'BRCA1', 'covid-19', 'cancer'].map((q, i) => (
              <button key={i} onClick={() => { setGraphEntity(q); queryGraph(q); }} className="px-2 py-1 text-[9px] bg-muted rounded hover:bg-muted/80 transition-colors">{q}</button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default GraphPage;
