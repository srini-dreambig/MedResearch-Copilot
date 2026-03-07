import React from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { useTheme } from '@/contexts/ThemeContext';
import { Button } from '@/components/ui/button';
import { Microscope, Search, BookOpen, GitBranch, ArrowRight, Database, Brain, FileText, Sun, Moon } from 'lucide-react';

const LandingPage = () => {
  const { login } = useAuth();
  const { theme, toggleTheme } = useTheme();

  const features = [
    {
      icon: Search,
      title: 'Semantic Search',
      description: 'Search across millions of papers with natural language queries'
    },
    {
      icon: Brain,
      title: 'AI Reasoning',
      description: 'Multi-agent system synthesizes insights from multiple sources'
    },
    {
      icon: GitBranch,
      title: 'Knowledge Graph',
      description: 'Explore drug-disease-gene relationships visually'
    },
    {
      icon: FileText,
      title: 'Evidence Panel',
      description: 'Every answer backed by citations from indexed papers'
    }
  ];

  const sources = [
    { name: 'PubMed', papers: '40M+' },
    { name: 'bioRxiv', papers: '250K+' },
    { name: 'medRxiv', papers: '80K+' }
  ];

  return (
    <div className="min-h-screen gradient-light">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 border-b border-border bg-background/80 backdrop-blur-sm">
        <div className="max-w-6xl mx-auto px-4 h-12 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Microscope className="w-5 h-5 text-primary" />
            <span className="text-sm font-semibold">MedResearch Copilot</span>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              onClick={toggleTheme}
              className="w-8 h-8"
              data-testid="theme-toggle"
            >
              {theme === 'dark' ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            </Button>
            <Button
              size="sm"
              onClick={login}
              className="h-8 text-xs"
              data-testid="login-btn"
            >
              Sign In
            </Button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <main className="pt-24 pb-16 px-4">
        <div className="max-w-4xl mx-auto text-center">
          <div className="inline-flex items-center gap-1.5 px-2 py-1 rounded-full bg-primary/10 text-primary text-[10px] font-medium mb-4">
            <Database className="w-3 h-3" />
            <span>Powered by {sources.map(s => s.name).join(', ')}</span>
          </div>
          
          <h1 className="text-3xl md:text-4xl font-bold text-foreground mb-3 leading-tight">
            AI-Powered Medical Research Intelligence
          </h1>
          
          <p className="text-sm text-muted-foreground max-w-xl mx-auto mb-6">
            Transform millions of research papers into actionable insights. 
            Ask questions, explore relationships, and accelerate your research with AI.
          </p>

          <Button
            size="lg"
            onClick={login}
            className="h-10 px-6 text-sm"
            data-testid="get-started-btn"
          >
            Get Started
            <ArrowRight className="w-4 h-4 ml-2" />
          </Button>
        </div>

        {/* Features Grid */}
        <div className="max-w-4xl mx-auto mt-16 grid grid-cols-2 md:grid-cols-4 gap-3">
          {features.map((feature, i) => (
            <div
              key={i}
              className="p-4 rounded-lg border border-border bg-card hover:border-primary/30 transition-colors"
              data-testid={`feature-card-${i}`}
            >
              <feature.icon className="w-5 h-5 text-primary mb-2" />
              <h3 className="text-xs font-semibold mb-1">{feature.title}</h3>
              <p className="text-[10px] text-muted-foreground leading-relaxed">{feature.description}</p>
            </div>
          ))}
        </div>

        {/* Data Sources */}
        <div className="max-w-3xl mx-auto mt-12 p-4 rounded-lg border border-border bg-card">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-xs font-semibold mb-1">Indexed Research Sources</h3>
              <p className="text-[10px] text-muted-foreground">Real-time ingestion from major medical databases</p>
            </div>
            <div className="flex gap-4">
              {sources.map((source, i) => (
                <div key={i} className="text-center">
                  <div className="text-lg font-bold text-primary">{source.papers}</div>
                  <div className="text-[10px] text-muted-foreground">{source.name}</div>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Architecture Preview */}
        <div className="max-w-4xl mx-auto mt-12">
          <h2 className="text-sm font-semibold text-center mb-4">How It Works</h2>
          <div className="grid grid-cols-5 gap-2">
            {[
              { icon: BookOpen, label: 'Papers' },
              { icon: Database, label: 'Process' },
              { icon: Search, label: 'Index' },
              { icon: Brain, label: 'Reason' },
              { icon: FileText, label: 'Answer' }
            ].map((step, i) => (
              <div key={i} className="text-center">
                <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-1">
                  <step.icon className="w-4 h-4 text-primary" />
                </div>
                <span className="text-[10px] text-muted-foreground">{step.label}</span>
              </div>
            ))}
          </div>
        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-border py-4 px-4">
        <div className="max-w-6xl mx-auto flex items-center justify-between text-[10px] text-muted-foreground">
          <span>MedResearch Copilot - AI for Scientific Discovery</span>
          <span>Built with PubMed, bioRxiv, medRxiv data</span>
        </div>
      </footer>
    </div>
  );
};

export default LandingPage;
