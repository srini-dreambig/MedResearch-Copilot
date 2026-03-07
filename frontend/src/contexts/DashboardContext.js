import React, { createContext, useContext, useState, useCallback } from 'react';
import axios from 'axios';

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;
const DashboardContext = createContext(null);

export const useDashboard = () => useContext(DashboardContext);

export const DashboardProvider = ({ children }) => {
  const [selectedModel, setSelectedModel] = useState('gpt-5.2');
  const [selectedProvider, setSelectedProvider] = useState('openai');
  const [graphStats, setGraphStats] = useState(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const models = {
    openai: [{ value: 'gpt-5.2', label: 'GPT-5.2' }, { value: 'gpt-4o', label: 'GPT-4o' }, { value: 'gpt-4o-mini', label: 'GPT-4o Mini' }],
    anthropic: [{ value: 'claude-sonnet-4.5', label: 'Sonnet 4.5' }, { value: 'claude-haiku-4.5', label: 'Haiku 4.5' }],
    gemini: [{ value: 'gemini-3-flash', label: 'Gemini 3 Flash' }, { value: 'gemini-3-pro', label: 'Gemini 3 Pro' }]
  };

  const loadGraphStats = useCallback(async () => {
    try {
      const response = await axios.get(`${API}/graph/stats`, { withCredentials: true });
      setGraphStats(response.data);
    } catch (error) {
      console.error('Graph stats error:', error);
    }
  }, []);

  return (
    <DashboardContext.Provider value={{
      API, selectedModel, setSelectedModel, selectedProvider, setSelectedProvider,
      models, graphStats, loadGraphStats, sidebarCollapsed, setSidebarCollapsed
    }}>
      {children}
    </DashboardContext.Provider>
  );
};
