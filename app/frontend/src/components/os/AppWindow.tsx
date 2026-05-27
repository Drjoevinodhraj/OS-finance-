import { X, Minus } from 'lucide-react';
import { useCallback, useEffect, useRef, useState } from 'react';

interface WindowProps {
  id: string;
  title: string;
  icon?: React.ReactNode;
  color?: string;
  initialWidth?: number;
  initialHeight?: number;
  initialX?: number;
  initialY?: number;
  onClose: (id: string) => void;
  onFocus: (id: string) => void;
  children: React.ReactNode;
  zIndex: number;
  isFocused: boolean;
}

export function AppWindow({
  id, title, icon, color = '#4f6ef5',
  initialWidth = 900, initialHeight = 600,
  initialX = 100, initialY = 50,
  onClose, onFocus, children, zIndex, isFocused,
}: WindowProps) {
  const [pos, setPos] = useState({ x: initialX, y: initialY });
  const [size, setSize] = useState({ w: initialWidth, h: initialHeight });
  const [isDragging, setIsDragging] = useState(false);
  const [dragAnchor, setDragAnchor] = useState({ x: 0, y: 0 });
  const [isResizing, setIsResizing] = useState<string | null>(null);
  const [resizeStart, setResizeStart] = useState({ x: 0, y: 0, w: 0, h: 0 });
  const [isMaximized, setIsMaximized] = useState(false);
  const [prevBounds, setPrevBounds] = useState({ x: 0, y: 0, w: 0, h: 0 });
  const [showGlow, setShowGlow] = useState(false);
  const windowRef = useRef<HTMLDivElement>(null);

  const handleMouseDown = useCallback((e: React.MouseEvent) => {
    if ((e.target as HTMLElement).closest('.window-controls')) return;
    onFocus(id);
    setIsDragging(true);
    setDragAnchor({ x: e.clientX - pos.x, y: e.clientY - pos.y });
  }, [id, onFocus, pos]);

  const handleResizeStart = useCallback((direction: string, e: React.MouseEvent) => {
    e.stopPropagation();
    onFocus(id);
    setIsResizing(direction);
    setResizeStart({ x: e.clientX, y: e.clientY, w: size.w, h: size.h });
  }, [id, onFocus, size]);

  useEffect(() => {
    if (!isDragging && !isResizing) return;
    const handleMouseMove = (e: MouseEvent) => {
      if (isDragging && !isMaximized) {
        setPos({
          x: Math.max(0, e.clientX - dragAnchor.x),
          y: Math.max(0, e.clientY - dragAnchor.y),
        });
      }
      if (isResizing) {
        const dx = e.clientX - resizeStart.x;
        const dy = e.clientY - resizeStart.y;
        let newW = resizeStart.w;
        let newH = resizeStart.h;
        if (isResizing.includes('e')) newW = Math.max(400, resizeStart.w + dx);
        if (isResizing.includes('w')) newW = Math.max(400, resizeStart.w - dx);
        if (isResizing.includes('s')) newH = Math.max(300, resizeStart.h + dy);
        if (isResizing.includes('n')) newH = Math.max(300, resizeStart.h - dy);
        setSize({ w: newW, h: newH });
      }
    };
    const handleMouseUp = () => {
      setIsDragging(false);
      setIsResizing(null);
    };
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
    return () => {
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [isDragging, isResizing, dragAnchor, isMaximized, resizeStart]);

  useEffect(() => {
    setShowGlow(true);
    const t = setTimeout(() => setShowGlow(false), 600);
    return () => clearTimeout(t);
  }, [isFocused]);

  const toggleMaximize = () => {
    if (isMaximized) {
      setPos({ x: prevBounds.x, y: prevBounds.y });
      setSize({ w: prevBounds.w, h: prevBounds.h });
      setIsMaximized(false);
    } else {
      setPrevBounds({ x: pos.x, y: pos.y, w: size.w, h: size.h });
      setPos({ x: 0, y: 0 });
      setSize({ w: window.innerWidth, h: window.innerHeight - 60 });
      setIsMaximized(true);
    }
  };

  return (
    <div
      ref={windowRef}
      className="absolute rounded-xl overflow-hidden"
      style={{
        left: pos.x, top: pos.y,
        width: size.w, height: size.h,
        zIndex,
        background: 'hsla(var(--background) / 0.9)',
        backdropFilter: 'blur(24px)',
        WebkitBackdropFilter: 'blur(24px)',
        border: '1px solid',
        borderColor: isFocused ? `${color}35` : 'hsla(var(--border) / 0.25)',
        boxShadow: isFocused
          ? `0 32px 64px -12px rgba(0,0,0,0.5), 0 0 0 1px ${color}15, ${showGlow ? `0 0 40px ${color}20` : 'none'}`
          : '0 16px 32px -8px rgba(0,0,0,0.3)',
        transition: isDragging || isResizing ? 'none' : 'box-shadow 0.3s ease, border-color 0.2s ease',
      }}
      onClick={() => onFocus(id)}
    >
      {/* Glass shine overlay */}
      <div className="absolute inset-0 pointer-events-none rounded-xl"
        style={{
          background: 'linear-gradient(180deg, hsla(0,0%,100%,0.03) 0%, transparent 40%)',
        }}
      />

      {/* Title bar */}
      <div
        className="relative flex items-center gap-2 px-3 h-10 cursor-default select-none"
        style={{
          background: isFocused
            ? `linear-gradient(135deg, ${color}12, transparent)`
            : 'hsla(var(--muted) / 0.5)',
          borderBottom: '1px solid',
          borderColor: isFocused ? `${color}20` : 'hsla(var(--border) / 0.2)',
        }}
        onMouseDown={handleMouseDown}
        onDoubleClick={toggleMaximize}
      >
        <div className="flex items-center gap-1.5 window-controls">
          <button
            onClick={(e) => { e.stopPropagation(); onClose(id); }}
            className="w-3 h-3 rounded-full bg-red-500/70 hover:bg-red-500 transition-all flex items-center justify-center group active:scale-90"
          >
            <X size={8} className="opacity-0 group-hover:opacity-100 text-white" />
          </button>
          <button
            onClick={(e) => { e.stopPropagation(); toggleMaximize(); }}
            className="w-3 h-3 rounded-full bg-yellow-500/70 hover:bg-yellow-500 transition-all flex items-center justify-center group active:scale-90"
          >
            <Minus size={8} className="opacity-0 group-hover:opacity-100 text-white" />
          </button>
          <div className="w-3 h-3 rounded-full bg-green-500/70 hover:bg-green-500 transition-all" />
        </div>
        <div className="flex items-center gap-1.5 ml-2.5 flex-1 min-w-0">
          {icon && <span className="shrink-0 opacity-70">{icon}</span>}
          <span className={`text-xs font-medium truncate ${isFocused ? 'text-foreground/80' : 'text-muted-foreground/60'}`}>
            {title}
          </span>
        </div>
      </div>

      {/* Content */}
      <div className="h-[calc(100%-40px)] overflow-auto">
        {children}
      </div>

      {/* Resize handles */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="absolute top-0 left-0 right-0 h-1 pointer-events-auto cursor-n-resize"
          onMouseDown={(e) => handleResizeStart('n', e)} />
        <div className="absolute bottom-0 left-0 right-0 h-1 pointer-events-auto cursor-s-resize"
          onMouseDown={(e) => handleResizeStart('s', e)} />
        <div className="absolute left-0 top-0 bottom-0 w-1 pointer-events-auto cursor-w-resize"
          onMouseDown={(e) => handleResizeStart('w', e)} />
        <div className="absolute right-0 top-0 bottom-0 w-1 pointer-events-auto cursor-e-resize"
          onMouseDown={(e) => handleResizeStart('e', e)} />
        <div className="absolute top-0 left-0 w-3 h-3 pointer-events-auto cursor-nw-resize"
          onMouseDown={(e) => handleResizeStart('nw', e)} />
        <div className="absolute top-0 right-0 w-3 h-3 pointer-events-auto cursor-ne-resize"
          onMouseDown={(e) => handleResizeStart('ne', e)} />
        <div className="absolute bottom-0 left-0 w-3 h-3 pointer-events-auto cursor-sw-resize"
          onMouseDown={(e) => handleResizeStart('sw', e)} />
        <div className="absolute bottom-0 right-0 w-3 h-3 pointer-events-auto cursor-se-resize"
          onMouseDown={(e) => handleResizeStart('se', e)} />
      </div>
    </div>
  );
}
