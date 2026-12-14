export function StatCard({ title, value, subtitle, icon: Icon, tone = 'default' }) {
  const toneColors = {
    default: { bg: '#f1f5f9', fg: '#334155' },
    accent: { bg: '#eff6ff', fg: '#1e3a8a' },
    success: { bg: '#ecfdf5', fg: '#059669' },
    warning: { bg: '#fffbeb', fg: '#d97706' },
    danger: { bg: '#fef2f2', fg: '#dc2626' },
  };
  const palette = toneColors[tone] || toneColors.default;

  return (
    <div
      className="card"
      style={{
        padding: '18px 20px',
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        gap: 10,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 10 }}>
        <span style={{ fontSize: 12.5, fontWeight: 500, color: 'var(--text-muted)' }}>{title}</span>
        {Icon && (
          <div
            style={{
              width: 32,
              height: 32,
              borderRadius: 8,
              background: palette.bg,
              color: palette.fg,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0,
            }}
          >
            <Icon size={16} />
          </div>
        )}
      </div>
      <div
        className="tabular-nums"
        style={{ fontSize: 22, fontWeight: 700, color: 'var(--text-primary)', letterSpacing: '-0.02em' }}
      >
        {value}
      </div>
      {subtitle && <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{subtitle}</div>}
    </div>
  );
}
