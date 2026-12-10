import { useEffect, useRef } from 'react';
import cyberDashboardBg from '@/assets/cyber-dashboard-bg.png';

export default function CyberBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const prefersReducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (prefersReducedMotion) return;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const setSize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };
    setSize();
    window.addEventListener('resize', setSize);

    const nodes: { x: number; y: number; vx: number; vy: number; radius: number }[] = [];
    const numNodes = Math.min(24, Math.max(12, Math.floor((window.innerWidth * window.innerHeight) / 65000)));

    for (let i = 0; i < numNodes; i++) {
      nodes.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height,
        vx: (Math.random() - 0.5) * 0.45,
        vy: (Math.random() - 0.5) * 0.45,
        radius: Math.random() * 1.4 + 0.6,
      });
    }

    let animationFrameId = 0;
    let lastTime = 0;
    const frameInterval = 1000 / 30; // Cap at 30fps to keep UI interaction at 60fps

    const draw = (now: number) => {
      animationFrameId = requestAnimationFrame(draw);
      if (document.hidden || now - lastTime < frameInterval) return;
      lastTime = now;

      ctx.clearRect(0, 0, canvas.width, canvas.height);

      for (const node of nodes) {
        node.x += node.vx;
        node.y += node.vy;
        if (node.x < 0 || node.x > canvas.width) node.vx *= -1;
        if (node.y < 0 || node.y > canvas.height) node.vy *= -1;
      }

      ctx.lineWidth = 0.6;
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[i].x - nodes[j].x;
          const dy = nodes[i].y - nodes[j].y;
          const distSq = dx * dx + dy * dy;

          if (distSq < 22500) {
            const alpha = 1 - Math.sqrt(distSq) / 150;
            ctx.strokeStyle = `rgba(0, 240, 255, ${alpha * 0.14})`;
            ctx.beginPath();
            ctx.moveTo(nodes[i].x, nodes[i].y);
            ctx.lineTo(nodes[j].x, nodes[j].y);
            ctx.stroke();
          }
        }
      }

      ctx.fillStyle = 'rgba(168, 85, 247, 0.45)';
      for (const node of nodes) {
        ctx.beginPath();
        ctx.arc(node.x, node.y, node.radius, 0, Math.PI * 2);
        ctx.fill();
      }
    };

    animationFrameId = requestAnimationFrame(draw);

    return () => {
      window.removeEventListener('resize', setSize);
      cancelAnimationFrame(animationFrameId);
    };
  }, []);

  return (
    <div className="fixed inset-0 pointer-events-none z-[-1] overflow-hidden bg-background">
      <div
        className="absolute inset-0 opacity-12 bg-cover bg-center"
        style={{ backgroundImage: `url(${cyberDashboardBg})` }}
      />
      <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:40px_40px] opacity-35" />
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full opacity-55" />
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_0%,rgba(5,10,24,0.92)_100%)]" />
      <div className="absolute top-[-10%] left-[-10%] w-[36%] h-[36%] rounded-full bg-primary/10 blur-[80px]" />
      <div className="absolute bottom-[-10%] right-[-10%] w-[36%] h-[36%] rounded-full bg-secondary/10 blur-[80px]" />
    </div>
  );
}
