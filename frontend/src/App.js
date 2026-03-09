import React from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, useLocation, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { ThemeProvider } from "@/contexts/ThemeContext";
import { DashboardProvider } from "@/contexts/DashboardContext";
import { Toaster } from "@/components/ui/sonner";
import LandingPage from "@/pages/LandingPage";
import AuthCallback from "@/pages/AuthCallback";
import DashboardLayout from "@/components/DashboardLayout";
import ChatPage from "@/pages/ChatPage";
import SearchPage from "@/pages/SearchPage";
import LibraryPage from "@/pages/LibraryPage";
import GraphPage from "@/pages/GraphPage";
import TrendsPage from "@/pages/TrendsPage";
import AlertsPage from "@/pages/AlertsPage";
import IngestPage from "@/pages/IngestPage";
import WorkspacePage from "@/pages/WorkspacePage";

const ProtectedRoute = ({ children }) => {
  const { user, loading, checkAuth } = useAuth();
  const location = useLocation();

  // AuthCallback passes user in navigation state as immediate fallback
  if (location.state?.user) return children;

  // Context has the user
  if (user) return children;

  // Still loading initial auth check
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <div className="loading-dots mb-3 justify-center"><span></span><span></span><span></span></div>
          <p className="text-xs text-muted-foreground">Loading...</p>
        </div>
      </div>
    );
  }

  // Not authenticated
  return <Navigate to="/" replace />;
};

const AppRouter = () => {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/auth/callback" element={<AuthCallback />} />
      <Route path="/dashboard" element={
        <ProtectedRoute>
          <DashboardProvider>
            <DashboardLayout />
          </DashboardProvider>
        </ProtectedRoute>
      }>
        <Route index element={<ChatPage />} />
        <Route path="search" element={<SearchPage />} />
        <Route path="library" element={<LibraryPage />} />
        <Route path="workspace" element={<WorkspacePage />} />
        <Route path="graph" element={<GraphPage />} />
        <Route path="trends" element={<TrendsPage />} />
        <Route path="alerts" element={<AlertsPage />} />
        <Route path="ingest" element={<IngestPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <div className="App">
          <BrowserRouter>
            <AppRouter />
          </BrowserRouter>
          <Toaster />
        </div>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
