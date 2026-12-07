import { useEffect, useRef } from 'react';
import { useTheme } from '../context/ThemeContext';

interface NodePoint {
  x: number;
  y: number;
  vx: number;
  vy: number;
  radius: number;
}

export function InteractiveBackground() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const { theme } = useTheme();

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animId = 0;
    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);

    const mouse = { x: -9999, y: -9999, active: false };

    const handleResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    };

    const handleMouseMove = (e: MouseEvent) => {
      mouse.x = e.clientX;
      mouse.y = e.clientY;
      mouse.active = true;
    };

    const handleMouseLeave = () => {
      mouse.active = false;
    };

    window.addEventListener('resize', handleResize);
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseleave', handleMouseLeave);

    // Ambient floating constellation nodes
    const nodeCount = Math.min(58, Math.max(28, Math.floor((width * height) / 24000)));
    const nodes: NodePoint[] = Array.from({ length: nodeCount }, () => ({
      x: Math.random() * width,
      y: Math.random() * height,
      vx: (Math.random() - 0.5) * 0.45,
      vy: (Math.random() - 0.5) * 0.45,
      radius: Math.random() * 1.4 + 1.0
    }));

    let time = 0;

    const render = () => {
      time += 0.016;
      ctx.clearRect(0, 0, width, height);

      const isLight = theme === 'light';
      const primaryRgb = isLight ? '76, 98, 212' : '143, 162, 255';
      const secondaryRgb = isLight ? '56, 130, 210' : '111, 179, 255';

      // 1. Subtle diagonal 3D DNA Double-Helix structure
      const dnaCount = 26;
      const dnaPoints: { x: number; y: number; z: number }[] = [];
      const startX = width * 0.12;
      const endX = width * 0.88;
      const centerY = height * 0.5;
      const amplitude = Math.min(72, height * 0.11);

      for (let i = 0; i < dnaCount; i++) {
        const t = i / (dnaCount - 1);
        const baseX = startX + (endX - startX) * t;
        const baseY = centerY + (t - 0.5) * (height * 0.24);
        const phase = t * Math.PI * 3.2 - time * 0.85;

        const y1 = baseY + Math.sin(phase) * amplitude;
        const z1 = Math.cos(phase);
        const y2 = baseY + Math.sin(phase + Math.PI) * amplitude;
        const z2 = Math.cos(phase + Math.PI);

        // Subtle cursor repulsion/attraction on DNA strands
        let dx1 = 0;
        let dy1 = 0;
        let dx2 = 0;
        let dy2 = 0;
        if (mouse.active) {
          const dist1 = Math.hypot(mouse.x - baseX, mouse.y - y1);
          if (dist1 < 180) {
            const pull = (1 - dist1 / 180) * 14;
            dx1 = ((mouse.x - baseX) / (dist1 || 1)) * pull;
            dy1 = ((mouse.y - y1) / (dist1 || 1)) * pull;
          }
          const dist2 = Math.hypot(mouse.x - baseX, mouse.y - y2);
          if (dist2 < 180) {
            const pull = (1 - dist2 / 180) * 14;
            dx2 = ((mouse.x - baseX) / (dist2 || 1)) * pull;
            dy2 = ((mouse.y - y2) / (dist2 || 1)) * pull;
          }
        }

        const p1 = { x: baseX + dx1, y: y1 + dy1, z: z1 };
        const p2 = { x: baseX + dx2, y: y2 + dy2, z: z2 };
        dnaPoints.push(p1, p2);

        // Draw DNA base-pair rung string
        ctx.beginPath();
        ctx.moveTo(p1.x, p1.y);
        ctx.lineTo(p2.x, p2.y);
        ctx.strokeStyle = `rgba(${primaryRgb}, 0.08)`;
        ctx.lineWidth = 1;
        ctx.stroke();

        // Draw strand backbone segments
        if (i > 0) {
          const prev1 = dnaPoints[(i - 1) * 2];
          const prev2 = dnaPoints[(i - 1) * 2 + 1];

          ctx.beginPath();
          ctx.moveTo(prev1.x, prev1.y);
          ctx.lineTo(p1.x, p1.y);
          ctx.strokeStyle = `rgba(${primaryRgb}, ${0.14 + (p1.z + 1) * 0.06})`;
          ctx.lineWidth = 1.1;
          ctx.stroke();

          ctx.beginPath();
          ctx.moveTo(prev2.x, prev2.y);
          ctx.lineTo(p2.x, p2.y);
          ctx.strokeStyle = `rgba(${secondaryRgb}, ${0.14 + (p2.z + 1) * 0.06})`;
          ctx.lineWidth = 1.1;
          ctx.stroke();
        }
      }

      // Draw DNA nodes
      for (const p of dnaPoints) {
        const alpha = 0.2 + (p.z + 1) * 0.14;
        ctx.beginPath();
        ctx.arc(p.x, p.y, 1.8 + (p.z + 1) * 0.5, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${primaryRgb}, ${alpha})`;
        ctx.fill();
      }

      // 2. Update & draw ambient nodes + cursor string connections
      for (let i = 0; i < nodes.length; i++) {
        const n = nodes[i];
        n.x += n.vx;
        n.y += n.vy;

        if (n.x < 0 || n.x > width) n.vx *= -1;
        if (n.y < 0 || n.y > height) n.vy *= -1;

        // Gentle magnetic attraction toward cursor
        if (mouse.active) {
          const dx = mouse.x - n.x;
          const dy = mouse.y - n.y;
          const dist = Math.hypot(dx, dy);
          if (dist < 190 && dist > 1) {
            n.x += (dx / dist) * 0.45;
            n.y += (dy / dist) * 0.45;

            const alpha = (1 - dist / 190) * 0.48;
            ctx.beginPath();
            ctx.moveTo(n.x, n.y);
            ctx.lineTo(mouse.x, mouse.y);
            ctx.strokeStyle = `rgba(${primaryRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1;
            ctx.stroke();
          }
        }

        // Connect neighboring nodes
        for (let j = i + 1; j < nodes.length; j++) {
          const m = nodes[j];
          const dist = Math.hypot(n.x - m.x, n.y - m.y);
          if (dist < 130) {
            const alpha = (1 - dist / 130) * 0.14;
            ctx.beginPath();
            ctx.moveTo(n.x, n.y);
            ctx.lineTo(m.x, m.y);
            ctx.strokeStyle = `rgba(${secondaryRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 0.8;
            ctx.stroke();
          }
        }

        ctx.beginPath();
        ctx.arc(n.x, n.y, n.radius, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${primaryRgb}, 0.28)`;
        ctx.fill();
      }

      // Connect DNA nodes near cursor with glowing strings
      if (mouse.active) {
        for (const p of dnaPoints) {
          const dist = Math.hypot(mouse.x - p.x, mouse.y - p.y);
          if (dist < 175) {
            const alpha = (1 - dist / 175) * 0.55;
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(mouse.x, mouse.y);
            ctx.strokeStyle = `rgba(${primaryRgb}, ${alpha.toFixed(3)})`;
            ctx.lineWidth = 1.15;
            ctx.stroke();
          }
        }
      }

      animId = requestAnimationFrame(render);
    };

    animId = requestAnimationFrame(render);

    return () => {
      cancelAnimationFrame(animId);
      window.removeEventListener('resize', handleResize);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseleave', handleMouseLeave);
    };
  }, [theme]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="interactive-dna-bg"
    />
  );
}

export default InteractiveBackground;
