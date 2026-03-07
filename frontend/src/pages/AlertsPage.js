import React, { useState, useEffect } from 'react';
import { useDashboard } from '@/contexts/DashboardContext';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Badge } from '@/components/ui/badge';
import { Loader2, Activity, Plus, Trash2, Sun, Moon } from 'lucide-react';

const AlertsPage = () => {
  const { API } = useDashboard();
  const [alerts, setAlerts] = useState([]);
  const [alertsLoading, setAlertsLoading] = useState(false);
  const [newAlertName, setNewAlertName] = useState('');
  const [newAlertQuery, setNewAlertQuery] = useState('');
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => { loadAlerts(); }, []);

  const loadAlerts = async () => {
    setAlertsLoading(true);
    try {
      const [alertsResp, unreadResp] = await Promise.all([
        axios.get(`${API}/alerts`, { withCredentials: true }),
        axios.get(`${API}/alerts/matches/unread`, { withCredentials: true })
      ]);
      setAlerts(alertsResp.data.alerts || []);
      setUnreadCount(unreadResp.data.unread_count || 0);
    } catch (error) { console.error(error); }
    finally { setAlertsLoading(false); }
  };

  const createAlert = async () => {
    if (!newAlertName.trim() || !newAlertQuery.trim()) return;
    try {
      await axios.post(`${API}/alerts/create`, { name: newAlertName, query: newAlertQuery }, { withCredentials: true });
      setNewAlertName(''); setNewAlertQuery(''); loadAlerts();
    } catch (error) { console.error(error); }
  };

  const runAlert = async (alertId) => {
    try { await axios.post(`${API}/alerts/${alertId}/run`, {}, { withCredentials: true }); loadAlerts(); } catch (e) { console.error(e); }
  };

  const toggleAlert = async (alertId) => {
    try { await axios.post(`${API}/alerts/${alertId}/toggle`, {}, { withCredentials: true }); loadAlerts(); } catch (e) { console.error(e); }
  };

  const deleteAlert = async (alertId) => {
    try { await axios.delete(`${API}/alerts/${alertId}`, { withCredentials: true }); loadAlerts(); } catch (e) { console.error(e); }
  };

  return (
    <div className="h-full px-4 py-3 overflow-y-auto" data-testid="alerts-tab">
      <div className="max-w-2xl">
        <div className="p-3 rounded-lg border border-border bg-card mb-4">
          <h3 className="text-[10px] font-semibold mb-2 flex items-center gap-1.5"><Activity className="w-3.5 h-3.5 text-primary" />Create Research Alert</h3>
          <p className="text-[9px] text-muted-foreground mb-2">Get notified when new papers matching your query are published.</p>
          <div className="grid grid-cols-3 gap-2">
            <Input value={newAlertName} onChange={(e) => setNewAlertName(e.target.value)} placeholder="Alert name..." className="h-8 text-[11px]" data-testid="alert-name-input" />
            <Input value={newAlertQuery} onChange={(e) => setNewAlertQuery(e.target.value)} placeholder="Search query..." className="h-8 text-[11px] col-span-1" data-testid="alert-query-input" />
            <Button size="sm" className="h-8" onClick={createAlert} disabled={!newAlertName.trim() || !newAlertQuery.trim()} data-testid="create-alert-btn">
              <Plus className="w-3 h-3 mr-1" />Create Alert
            </Button>
          </div>
        </div>
        {unreadCount > 0 && (
          <div className="p-2 rounded-lg bg-primary/10 border border-primary/30 mb-3 flex items-center justify-between">
            <span className="text-[10px] text-primary font-medium">{unreadCount} new paper matches found!</span>
            <Button variant="ghost" size="sm" className="h-6 text-[9px]"
              onClick={() => axios.post(`${API}/alerts/matches/mark-read`, {}, { withCredentials: true }).then(loadAlerts)}>Mark all read</Button>
          </div>
        )}
        {alertsLoading ? (
          <div className="flex items-center justify-center py-8"><Loader2 className="w-5 h-5 animate-spin text-primary" /></div>
        ) : alerts.length > 0 ? (
          <div className="space-y-2">
            {alerts.map((alert) => (
              <div key={alert.alert_id} className={`p-3 rounded-lg border bg-card ${alert.enabled ? 'border-border' : 'border-border/50 opacity-60'}`} data-testid={`alert-${alert.alert_id}`}>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <h4 className="text-[11px] font-medium">{alert.name}</h4>
                      {alert.enabled ? <Badge variant="outline" className="text-[8px] h-4 px-1 bg-green-500/10 text-green-600 border-green-500/30">Active</Badge>
                        : <Badge variant="outline" className="text-[8px] h-4 px-1">Paused</Badge>}
                    </div>
                    <p className="text-[9px] text-muted-foreground mt-0.5">Query: {alert.query}</p>
                    <div className="flex items-center gap-3 mt-1 text-[8px] text-muted-foreground">
                      <span>Sources: {alert.sources?.join(', ')}</span>
                      <span>Matches: {alert.matches_count || 0}</span>
                      {alert.last_run && <span>Last run: {new Date(alert.last_run).toLocaleDateString()}</span>}
                    </div>
                  </div>
                  <div className="flex items-center gap-1">
                    <Button variant="ghost" size="icon" className="w-6 h-6" onClick={() => runAlert(alert.alert_id)} data-testid={`run-alert-${alert.alert_id}`}><Activity className="w-3 h-3" /></Button>
                    <Button variant="ghost" size="icon" className="w-6 h-6" onClick={() => toggleAlert(alert.alert_id)}>
                      {alert.enabled ? <Moon className="w-3 h-3" /> : <Sun className="w-3 h-3" />}
                    </Button>
                    <Button variant="ghost" size="icon" className="w-6 h-6 text-destructive" onClick={() => deleteAlert(alert.alert_id)}><Trash2 className="w-3 h-3" /></Button>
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
        <div className="mt-4 p-3 rounded-lg border border-border bg-muted/20">
          <h4 className="text-[9px] font-medium mb-2">Quick Alert Ideas</h4>
          <div className="flex flex-wrap gap-1">
            {['CAR-T therapy', 'CRISPR clinical trials', 'COVID variants', 'cancer biomarkers', 'AI diagnostics'].map((q, i) => (
              <button key={i} onClick={() => { setNewAlertName(q); setNewAlertQuery(q); }}
                className="px-2 py-1 text-[9px] bg-card rounded border border-border hover:border-primary/30 transition-colors">{q}</button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AlertsPage;
