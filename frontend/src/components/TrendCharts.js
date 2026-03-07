import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  AreaChart,
  Area
} from 'recharts';

const COLORS = ['#22c55e', '#3b82f6', '#f59e0b', '#ef4444', '#a855f7', '#06b6d4'];

// Entity Distribution Bar Chart
export const EntityBarChart = ({ data, height = 200 }) => {
  if (!data || data.length === 0) return null;

  const chartData = data.slice(0, 10).map(item => ({
    name: item.name?.length > 10 ? item.name.substring(0, 10) + '...' : item.name,
    count: item.paper_count || item.count || 0,
    fullName: item.name
  }));

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={chartData} layout="vertical" margin={{ top: 5, right: 20, left: 60, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
        <XAxis type="number" tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <YAxis 
          dataKey="name" 
          type="category" 
          tick={{ fontSize: 9 }} 
          stroke="hsl(var(--muted-foreground))"
          width={55}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: 'hsl(var(--card))',
            border: '1px solid hsl(var(--border))',
            borderRadius: '6px',
            fontSize: '10px'
          }}
          formatter={(value, name, props) => [value, props.payload.fullName]}
        />
        <Bar dataKey="count" fill="hsl(var(--primary))" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
};

// Timeline Area Chart
export const TimelineChart = ({ data, height = 200 }) => {
  if (!data || data.length === 0) return null;

  const chartData = data
    .filter(item => item.year && item.year !== 'Unknown')
    .sort((a, b) => a.year.localeCompare(b.year))
    .slice(-10);

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <defs>
          <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
            <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
        <XAxis dataKey="year" tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <YAxis tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <Tooltip
          contentStyle={{
            backgroundColor: 'hsl(var(--card))',
            border: '1px solid hsl(var(--border))',
            borderRadius: '6px',
            fontSize: '10px'
          }}
        />
        <Area 
          type="monotone" 
          dataKey="count" 
          stroke="hsl(var(--primary))" 
          fillOpacity={1} 
          fill="url(#colorCount)" 
        />
      </AreaChart>
    </ResponsiveContainer>
  );
};

// Source Distribution Pie Chart
export const SourcePieChart = ({ data, height = 200 }) => {
  if (!data || Object.keys(data).length === 0) return null;

  const chartData = Object.entries(data).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    value
  }));

  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie
          data={chartData}
          cx="50%"
          cy="50%"
          innerRadius={40}
          outerRadius={70}
          paddingAngle={2}
          dataKey="value"
          label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
          labelLine={{ stroke: 'hsl(var(--muted-foreground))', strokeWidth: 1 }}
        >
          {chartData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip
          contentStyle={{
            backgroundColor: 'hsl(var(--card))',
            border: '1px solid hsl(var(--border))',
            borderRadius: '6px',
            fontSize: '10px'
          }}
        />
      </PieChart>
    </ResponsiveContainer>
  );
};

// Entity Type Comparison Bar Chart
export const EntityTypeChart = ({ data, height = 200 }) => {
  if (!data) return null;

  const chartData = Object.entries(data).map(([type, entities]) => ({
    type: type.charAt(0).toUpperCase() + type.slice(1),
    count: entities?.length || 0
  }));

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
        <XAxis dataKey="type" tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <YAxis tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <Tooltip
          contentStyle={{
            backgroundColor: 'hsl(var(--card))',
            border: '1px solid hsl(var(--border))',
            borderRadius: '6px',
            fontSize: '10px'
          }}
        />
        <Bar dataKey="count" radius={[4, 4, 0, 0]}>
          {chartData.map((entry, index) => (
            <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
};

// Trending Topics Line Chart
export const TrendingLineChart = ({ data, height = 200 }) => {
  if (!data || data.length === 0) return null;

  const chartData = data.slice(0, 10).map((item, i) => ({
    name: item.name?.length > 8 ? item.name.substring(0, 8) + '...' : item.name,
    count: item.count || 0,
    rank: i + 1
  }));

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
        <XAxis dataKey="name" tick={{ fontSize: 8 }} stroke="hsl(var(--muted-foreground))" />
        <YAxis tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <Tooltip
          contentStyle={{
            backgroundColor: 'hsl(var(--card))',
            border: '1px solid hsl(var(--border))',
            borderRadius: '6px',
            fontSize: '10px'
          }}
        />
        <Line 
          type="monotone" 
          dataKey="count" 
          stroke="hsl(var(--primary))" 
          strokeWidth={2}
          dot={{ fill: 'hsl(var(--primary))', strokeWidth: 0, r: 3 }}
          activeDot={{ r: 5 }}
        />
      </LineChart>
    </ResponsiveContainer>
  );
};

// Relationship Strength Chart
export const RelationshipChart = ({ data, height = 200 }) => {
  if (!data || data.length === 0) return null;

  const chartData = data.slice(0, 8).map(rel => ({
    name: `${rel.source_name?.substring(0, 6)}→${rel.target_name?.substring(0, 6)}`,
    evidence: rel.evidence_count || 1,
    type: rel.relationship_type
  }));

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
        <XAxis dataKey="name" tick={{ fontSize: 8 }} stroke="hsl(var(--muted-foreground))" />
        <YAxis tick={{ fontSize: 9 }} stroke="hsl(var(--muted-foreground))" />
        <Tooltip
          contentStyle={{
            backgroundColor: 'hsl(var(--card))',
            border: '1px solid hsl(var(--border))',
            borderRadius: '6px',
            fontSize: '10px'
          }}
          formatter={(value, name, props) => [value, `${props.payload.type}`]}
        />
        <Bar dataKey="evidence" fill="#f59e0b" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
};
