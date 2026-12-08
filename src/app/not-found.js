export default function NotFound() {
  return (
    <main
      style={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        padding: '24px',
        background: 'var(--bg, #f5f5f7)',
        color: 'var(--ink, #1d1d1f)',
        fontFamily: 'Inter, system-ui, sans-serif',
      }}
    >
      <section
        style={{
          maxWidth: 440,
          width: '100%',
          padding: '32px 28px',
          borderRadius: 18,
          background: 'var(--card, #ffffff)',
          border: '1px solid var(--bd, rgba(0,0,0,0.08))',
          boxShadow: '0 12px 32px rgba(0,0,0,0.06)',
          textAlign: 'center',
        }}
      >
        <div
          style={{
            display: 'inline-block',
            padding: '4px 10px',
            borderRadius: 999,
            fontSize: 12,
            fontWeight: 600,
            background: 'rgba(10,132,255,0.1)',
            color: '#0a84ff',
            marginBottom: 12,
          }}
        >
          404
        </div>
        <h1 style={{ margin: '0 0 8px', fontSize: 22, fontWeight: 700, letterSpacing: '-0.02em' }}>
          Page not found
        </h1>
        <p style={{ margin: '0 0 22px', fontSize: 14, lineHeight: 1.55, color: 'var(--sub, #6e6e73)' }}>
          The page or standard you requested does not exist or has been moved.
        </p>
        <a
          href="/"
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '10px 18px',
            borderRadius: 10,
            background: '#0a84ff',
            color: '#ffffff',
            fontSize: 14,
            fontWeight: 600,
            textDecoration: 'none',
          }}
        >
          Return to Datum
        </a>
      </section>
    </main>
  );
}
