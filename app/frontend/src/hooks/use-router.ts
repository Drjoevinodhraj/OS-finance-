import { useTabsContext } from '@/contexts/tabs-context';
import { flowService } from '@/services/flow-service';
import { TabService } from '@/services/tab-service';
import { useCallback, useEffect, useRef } from 'react';

function getHashPath(): string {
  const hash = window.location.hash;
  if (!hash || hash === '#/' || hash === '#') return '/';
  return hash.startsWith('#') ? hash.slice(1) : hash;
}

export function useRouter() {
  const { openTab, closeAllTabs, tabs, activeTabId } = useTabsContext();
  const previousTabIdRef = useRef<string | null>(null);
  const syncingRef = useRef(false);

  // Navigate to a route
  const navigate = useCallback((path: string) => {
    window.location.hash = path;
  }, []);

  // Handle hash change -> open tab
  const handleRoute = useCallback(async (path: string) => {
    if (syncingRef.current) return;
    syncingRef.current = true;

    try {
      if (path === '/' || path === '') {
        closeAllTabs();
        return;
      }

      if (path === '/settings') {
        if (!tabs.some(t => t.type === 'settings')) {
          openTab(TabService.createSettingsTab());
        }
        return;
      }

      const flowMatch = path.match(/^\/flow\/(\d+)$/);
      if (flowMatch) {
        const flowId = parseInt(flowMatch[1], 10);
        const existing = tabs.find(t => t.type === 'flow' && t.flow?.id === flowId);
        if (!existing) {
          try {
            const flow = await flowService.getFlow(flowId);
            openTab(TabService.createFlowTab(flow));
          } catch {
            console.warn(`Flow ${flowId} not found, staying on dashboard`);
            navigate('/');
          }
        }
        return;
      }
    } finally {
      syncingRef.current = false;
    }
  }, [openTab, closeAllTabs, tabs, navigate]);

  // Listen for hash changes (browser back/forward)
  useEffect(() => {
    const onHashChange = () => {
      const path = getHashPath();
      handleRoute(path);
    };

    window.addEventListener('hashchange', onHashChange);

    // Handle initial hash on mount
    const initialPath = getHashPath();
    if (initialPath !== '/') {
      handleRoute(initialPath);
    }

    return () => window.removeEventListener('hashchange', onHashChange);
  }, [handleRoute]);

  // Sync hash when active tab changes
  useEffect(() => {
    if (syncingRef.current) return;
    if (!activeTabId) {
      if (previousTabIdRef.current !== null) {
        navigate('/');
      }
      previousTabIdRef.current = null;
      return;
    }

    const activeTab = tabs.find(t => t.id === activeTabId);
    if (!activeTab) return;

    let path = '';
    if (activeTab.type === 'flow' && activeTab.flow) {
      path = `/flow/${activeTab.flow.id}`;
    } else if (activeTab.type === 'settings') {
      path = '/settings';
    }

    if (path) {
      const currentHash = getHashPath();
      if (currentHash !== path) {
        navigate(path);
      }
    }

    previousTabIdRef.current = activeTabId;
  }, [activeTabId, tabs, navigate]);

  return { navigate };
}
