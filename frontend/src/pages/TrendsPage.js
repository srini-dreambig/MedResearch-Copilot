import React, { useState, useEffect } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Loader2, TrendingUp, BarChart3, Activity, Flame, Clock, Download, LineChart } from 'lucide-react';
import { EntityBarChart, TimelineChart, SourcePieChart, EntityTypeChart, TrendingLineChart, RelationshipChart } from '@/components/TrendCharts';

const getEntityColor = (type) => ({
  drugs: 'bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30',
  diseases: 'bg-red-500/10 text-red-600 dark:text-red-400 border-red-500/30',
  genes: 'bg-purple-500/10 text-purple-600 dark:text-purple-400 border-purple-500/30',
  biomarkers: 'bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/30',
  outcomes: 'bg-green-500/10 text-green-600 dark:text-green-400 border-green-500/30'
}[type] || 'bg-gray-500/10 text-gray-600 border-gray-500/30');

const TrendsPage = () => {
  const { API } = useDashboard();
  const navigate = useNavigate();
  const [trendsOverview, setTrendsOverview] = useState(null);
  const [emergingResearch, setEmergingResearch] = useState(null);
  const [trendsLoading, setTrendsLoading] = useState(false);
  const [selectedTrendType, setSelectedTrendType] = useState('drugs');

  useEffect(() => { loadTrendsOverview(); }, []);

  const loadTrendsOverview = async () => {
    setTrendsLoading(true);
    try {
      const [trendsResp, emergingResp] = await Promise.all([
        axios.get(`${API}/trends/overview`, { withCredentials: true }),
        axios.get(`${API}/trends/emerging`, { withCredentials: true }).catch(() => ({ data: null }))
      ]);
      setTrendsOverview(trendsResp.data);
      setEmergingResearch(emergingResp.data);
    } catch (error) { console.error(error); }
    finally { setTrendsLoading(false); }
  };

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="trends-tab">
      <div className="flex items-center justify-between mb-3">
        <p className="text-[9px] text-muted-foreground">Emerging topics, hot research areas, and entity analytics</p>
        <Button variant="outline" size="sm" className="h-6 text-[9px]" onClick={loadTrendsOverview} disabled={trendsLoading}>
          {trendsLoading ? <Loader2 className="w-3 h-3 animate-spin mr-1" /> : <Activity className="w-3 h-3 mr-1" />}Refresh
        </Button>
      </div>
      {trendsLoading && !trendsOverview ? (
        <div className="flex items-center justify-center py-12"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
      ) : trendsOverview ? (
        <div className="space-y-3">
          <div className="grid grid-cols-4 gap-2">
            {[{ icon: BarChart3, label: 'Papers', value: Object.values(trendsOverview.papers_by_source || {}).reduce((a, b) => a + b, 0), color: 'text-primary' },
              { icon: TrendingUp, label: 'Top Entities', value: trendsOverview.top_entities?.length || 0, color: 'text-green-500' },
              { icon: Flame, label: 'Hot Relationships', value: trendsOverview.hot_relationships?.length || 0, color: 'text-orange-500' },
              { icon: Clock, label: 'Trending', value: trendsOverview.trending_topics?.length || 0, color: 'text-blue-500' }
            ].map((stat, i) => (
              <div key={i} className="p-2 rounded-lg border border-border bg-card">
                <div className="flex items-center gap-1.5 mb-1"><stat.icon className={`w-3.5 h-3.5 ${stat.color}`} /><span className="text-[9px] text-muted-foreground">{stat.label}</span></div>
                <div className="text-xl font-bold">{stat.value}</div>
              </div>
            ))}
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><LineChart className="w-3.5 h-3.5 text-primary" />Publication Timeline</h3>
              <TimelineChart data={trendsOverview.papers_by_year} height={160} />
            </div>
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><BarChart3 className="w-3.5 h-3.5 text-blue-500" />Source Distribution</h3>
              <SourcePieChart data={trendsOverview.papers_by_source} height={160} />
            </div>
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><Activity className="w-3.5 h-3.5 text-purple-500" />Entity Types</h3>
              <EntityTypeChart data={trendsOverview.entities_by_type} height={160} />
            </div>
          </div>
          {trendsOverview.trending_topics?.length > 0 && (
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><TrendingUp className="w-3.5 h-3.5 text-primary" />Trending Topics</h3>
              <div className="grid grid-cols-2 gap-3">
                <div className="flex flex-wrap gap-1 content-start">
                  {trendsOverview.trending_topics.slice(0, 12).map((topic, i) => (
                    <div key={i} className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[9px] border ${getEntityColor(topic.type)}`}>
                      <span className="font-medium">{topic.name}</span><span className="text-[8px] opacity-70">{topic.count}</span>
                    </div>
                  ))}
                </div>
                <TrendingLineChart data={trendsOverview.trending_topics} height={120} />
              </div>
            </div>
          )}
          <div className="grid grid-cols-2 gap-3">
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><BarChart3 className="w-3.5 h-3.5 text-primary" />Most Cited Entities</h3>
              <EntityBarChart data={trendsOverview.top_entities} height={200} />
            </div>
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><Flame className="w-3.5 h-3.5 text-orange-500" />Relationship Strength</h3>
              <RelationshipChart data={trendsOverview.hot_relationships} height={200} />
            </div>
          </div>
          {emergingResearch?.hot_research_areas?.length > 0 && (
            <div className="p-3 rounded-lg border border-border bg-card">
              <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><Activity className="w-3.5 h-3.5 text-green-500" />Hot Research Areas</h3>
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
                  <div key={i} className={`p-1.5 rounded border ${getEntityColor(selectedTrendType)} cursor-pointer hover:opacity-80`}
                    onClick={() => navigate(`/dashboard/graph?entity=${entity.name}`)}>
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
          <Button size="sm" variant="outline" onClick={() => navigate('/dashboard/ingest')}><Download className="w-3 h-3 mr-1" />Ingest Papers</Button>
        </div>
      )}
    </div>
  );
};

export default TrendsPage;
