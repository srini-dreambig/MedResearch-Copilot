import React, { useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';

const KnowledgeGraphViz = ({ data, onNodeClick, width = 800, height = 500 }) => {
  const svgRef = useRef(null);
  const [selectedNode, setSelectedNode] = useState(null);

  const getNodeColor = (type) => {
    const colors = {
      drugs: '#3b82f6',      // blue
      diseases: '#ef4444',   // red
      genes: '#a855f7',      // purple
      biomarkers: '#f59e0b', // amber
      outcomes: '#22c55e',   // green
      drug: '#3b82f6',
      disease: '#ef4444',
      gene: '#a855f7',
      biomarker: '#f59e0b',
      outcome: '#22c55e'
    };
    return colors[type] || '#6b7280';
  };

  const getNodeRadius = (paperCount) => {
    return Math.max(8, Math.min(20, 6 + Math.sqrt(paperCount || 1) * 2));
  };

  useEffect(() => {
    if (!data || !svgRef.current) return;

    // Clear previous
    d3.select(svgRef.current).selectAll('*').remove();

    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height);

    // Create container for zoom
    const container = svg.append('g');

    // Zoom behavior
    const zoom = d3.zoom()
      .scaleExtent([0.3, 3])
      .on('zoom', (event) => {
        container.attr('transform', event.transform);
      });

    svg.call(zoom);

    // Prepare nodes and links
    const nodes = [];
    const links = [];
    const nodeMap = new Map();

    // Add central entity
    if (data.entity) {
      const centralNode = {
        id: data.entity.name,
        name: data.entity.name,
        type: data.entity.entity_type,
        paperCount: data.entity.paper_ids?.length || 0,
        isCentral: true
      };
      nodes.push(centralNode);
      nodeMap.set(centralNode.id, centralNode);
    }

    // Add connected entities
    if (data.connected_entities) {
      data.connected_entities.forEach(ent => {
        if (!nodeMap.has(ent.name)) {
          const node = {
            id: ent.name,
            name: ent.name,
            type: ent.entity_type,
            paperCount: ent.paper_ids?.length || 0,
            isCentral: false
          };
          nodes.push(node);
          nodeMap.set(node.id, node);
        }
      });
    }

    // Add relationships as links
    if (data.relationships) {
      data.relationships.forEach(rel => {
        // Ensure both nodes exist
        if (!nodeMap.has(rel.source_name)) {
          const node = {
            id: rel.source_name,
            name: rel.source_name,
            type: rel.source_type,
            paperCount: 1,
            isCentral: false
          };
          nodes.push(node);
          nodeMap.set(node.id, node);
        }
        if (!nodeMap.has(rel.target_name)) {
          const node = {
            id: rel.target_name,
            name: rel.target_name,
            type: rel.target_type,
            paperCount: 1,
            isCentral: false
          };
          nodes.push(node);
          nodeMap.set(node.id, node);
        }

        links.push({
          source: rel.source_name,
          target: rel.target_name,
          type: rel.relationship_type,
          evidence: rel.evidence_count || 1
        });
      });
    }

    if (nodes.length === 0) return;

    // Create force simulation
    const simulation = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links)
        .id(d => d.id)
        .distance(100)
        .strength(0.5))
      .force('charge', d3.forceManyBody().strength(-200))
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide().radius(d => getNodeRadius(d.paperCount) + 10));

    // Arrow marker for directed edges
    svg.append('defs').append('marker')
      .attr('id', 'arrowhead')
      .attr('viewBox', '-0 -5 10 10')
      .attr('refX', 20)
      .attr('refY', 0)
      .attr('orient', 'auto')
      .attr('markerWidth', 6)
      .attr('markerHeight', 6)
      .append('path')
      .attr('d', 'M 0,-5 L 10,0 L 0,5')
      .attr('fill', '#9ca3af');

    // Draw links
    const link = container.append('g')
      .selectAll('line')
      .data(links)
      .enter()
      .append('line')
      .attr('stroke', '#9ca3af')
      .attr('stroke-opacity', 0.6)
      .attr('stroke-width', d => Math.max(1, Math.min(3, d.evidence / 2)))
      .attr('marker-end', 'url(#arrowhead)');

    // Link labels
    const linkLabel = container.append('g')
      .selectAll('text')
      .data(links)
      .enter()
      .append('text')
      .attr('font-size', '8px')
      .attr('fill', '#6b7280')
      .attr('text-anchor', 'middle')
      .text(d => d.type);

    // Draw nodes
    const node = container.append('g')
      .selectAll('g')
      .data(nodes)
      .enter()
      .append('g')
      .attr('cursor', 'pointer')
      .call(d3.drag()
        .on('start', dragstarted)
        .on('drag', dragged)
        .on('end', dragended));

    // Node circles
    node.append('circle')
      .attr('r', d => getNodeRadius(d.paperCount))
      .attr('fill', d => getNodeColor(d.type))
      .attr('stroke', d => d.isCentral ? '#000' : 'transparent')
      .attr('stroke-width', d => d.isCentral ? 2 : 0)
      .attr('opacity', 0.85)
      .on('mouseover', function(event, d) {
        d3.select(this)
          .transition()
          .duration(150)
          .attr('r', getNodeRadius(d.paperCount) * 1.2)
          .attr('opacity', 1);
      })
      .on('mouseout', function(event, d) {
        d3.select(this)
          .transition()
          .duration(150)
          .attr('r', getNodeRadius(d.paperCount))
          .attr('opacity', 0.85);
      })
      .on('click', (event, d) => {
        event.stopPropagation();
        setSelectedNode(d);
        if (onNodeClick) onNodeClick(d.name);
      });

    // Node labels
    node.append('text')
      .attr('dy', d => getNodeRadius(d.paperCount) + 12)
      .attr('text-anchor', 'middle')
      .attr('font-size', '9px')
      .attr('fill', 'currentColor')
      .text(d => d.name.length > 12 ? d.name.substring(0, 12) + '...' : d.name);

    // Simulation tick
    simulation.on('tick', () => {
      link
        .attr('x1', d => d.source.x)
        .attr('y1', d => d.source.y)
        .attr('x2', d => d.target.x)
        .attr('y2', d => d.target.y);

      linkLabel
        .attr('x', d => (d.source.x + d.target.x) / 2)
        .attr('y', d => (d.source.y + d.target.y) / 2);

      node.attr('transform', d => `translate(${d.x},${d.y})`);
    });

    // Drag functions
    function dragstarted(event, d) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      d.fx = d.x;
      d.fy = d.y;
    }

    function dragged(event, d) {
      d.fx = event.x;
      d.fy = event.y;
    }

    function dragended(event, d) {
      if (!event.active) simulation.alphaTarget(0);
      d.fx = null;
      d.fy = null;
    }

    return () => {
      simulation.stop();
    };
  }, [data, width, height, onNodeClick]);

  return (
    <div className="relative">
      <svg
        ref={svgRef}
        className="w-full border border-border rounded-lg bg-card/50"
        style={{ minHeight: height }}
      />
      {/* Legend */}
      <div className="absolute top-2 left-2 p-2 bg-card/90 backdrop-blur-sm rounded border border-border">
        <div className="text-[9px] font-medium mb-1">Legend</div>
        <div className="space-y-0.5">
          {[
            { type: 'drugs', label: 'Drugs' },
            { type: 'diseases', label: 'Diseases' },
            { type: 'genes', label: 'Genes' },
            { type: 'biomarkers', label: 'Biomarkers' }
          ].map(item => (
            <div key={item.type} className="flex items-center gap-1.5">
              <div
                className="w-2.5 h-2.5 rounded-full"
                style={{ backgroundColor: getNodeColor(item.type) }}
              />
              <span className="text-[8px] text-muted-foreground">{item.label}</span>
            </div>
          ))}
        </div>
      </div>
      {/* Selected node info */}
      {selectedNode && (
        <div className="absolute top-2 right-2 p-2 bg-card/90 backdrop-blur-sm rounded border border-border max-w-[150px]">
          <div className="text-[9px] font-medium">{selectedNode.name}</div>
          <div className="text-[8px] text-muted-foreground capitalize">{selectedNode.type}</div>
          <div className="text-[8px] text-muted-foreground">{selectedNode.paperCount} papers</div>
        </div>
      )}
    </div>
  );
};

export default KnowledgeGraphViz;
