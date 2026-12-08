'use client';

import { useState, useEffect } from 'react';
import { AppShell } from '../../AppShell.js';

export default function OpenRevitLinkPage() {
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  if (!mounted) {
    return (
      <main
        className="app-boot-shell"
        aria-busy="true"
        style={{
          minHeight: '100vh',
          display: 'grid',
          placeItems: 'center',
          background: 'var(--bg, #f5f5f7)',
          color: 'var(--sub, #6e6e73)',
          fontFamily: 'var(--font-inter), Inter, system-ui, sans-serif',
          fontSize: 14,
        }}
      >
        Loading Datum…
      </main>
    );
  }
  return <AppShell />;
}
