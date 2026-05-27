import { cn } from '@/lib/utils';
import { useState } from 'react';
import { APPS, CATEGORIES } from './apps';

interface DockProps {
  openApps: string[];
  onOpenApp: (id: string) => void;
  onFocusApp: (id: string) => void;
  focusedApp: string | null;
}

export function Dock({ openApps, onOpenApp, onFocusApp, focusedApp }: DockProps) {
  const [hoveredApp, setHoveredApp] = useState<string | null>(null);

  return (
    <div className="fixed bottom-8 left-1/2 -translate-x-1/2 z-50">
      <div className="flex items-end gap-1 px-3.5 py-2.5 rounded-2xl"
        style={{
          background: 'hsla(var(--background) / 0.65)',
          backdropFilter: 'blur(32px)',
          WebkitBackdropFilter: 'blur(32px)',
          border: '1px solid hsla(var(--border) / 0.15)',
          boxShadow: '0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px hsla(var(--border) / 0.05)',
        }}
      >
        {APPS.map((app) => {
          const Icon = app.icon;
          const isOpen = openApps.includes(app.id);
          const isFocused = focusedApp === app.id;
          const isHovered = hoveredApp === app.id;

          return (
            <button
              key={app.id}
              onClick={() => {
                if (isOpen) onFocusApp(app.id);
                else onOpenApp(app.id);
              }}
              onMouseEnter={() => setHoveredApp(app.id)}
              onMouseLeave={() => setHoveredApp(null)}
              className="group relative flex flex-col items-center gap-0.5 px-2 py-1 rounded-xl transition-all duration-150 active:scale-95"
              style={{
                transform: isHovered ? 'translateY(-4px) scale(1.08)' : 'translateY(0) scale(1)',
              }}
              title={app.title}
            >
              {/* Glow behind icon */}
              {isFocused && (
                <div className="absolute inset-0 rounded-xl opacity-20 blur-md transition-all duration-300"
                  style={{ background: app.color }}
                />
              )}

              {/* Icon */}
              <div className={cn(
                'relative p-1.5 rounded-lg transition-all duration-150',
                isFocused ? 'scale-110' : '',
                isHovered && !isFocused ? 'scale-105' : '',
              )}>
                <Icon size={22} className={cn(
                  'transition-all duration-150',
                  isFocused ? 'text-foreground drop-shadow-sm' : 'text-muted-foreground/60',
                  'group-hover:text-foreground/90',
                )} />
              </div>

              {/* Label */}
              <span className={cn(
                'text-[8px] font-semibold tracking-tight transition-all duration-150',
                isFocused ? 'text-foreground/70' : 'text-muted-foreground/40',
                'group-hover:text-foreground/70',
              )}>
                {app.title}
              </span>

              {/* Active indicator */}
              {isOpen && (
                <div className={cn(
                  'absolute -bottom-1 w-1 h-1 rounded-full transition-all duration-300',
                  isFocused ? 'w-3 h-1 rounded-full' : 'w-1 h-1',
                )}
                  style={{ background: isFocused ? app.color : 'hsla(var(--muted-foreground) / 0.3)' }}
                />
              )}
            </button>
          );
        })}

        {/* Divider */}
        <div className="w-px self-stretch mx-2"
          style={{ background: 'linear-gradient(180deg, transparent, hsla(var(--border) / 0.2), transparent)' }}
        />

        {/* Category dots */}
        <div className="flex flex-col gap-1.5 ml-1">
          {CATEGORIES.map(cat => (
            <div key={cat.id} className="flex items-center gap-1.5">
              <div className="w-1.5 h-1.5 rounded-full" style={{ background: cat.color }} />
              <span className="text-[7px] text-muted-foreground/40 uppercase tracking-widest font-semibold">{cat.label}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
