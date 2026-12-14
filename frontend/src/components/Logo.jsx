export function BrandMark({ size = 32, logoSrc = '' }) {
  if (logoSrc) {
    return (
      <img
        src={logoSrc}
        alt="Rabeeh Logo"
        style={{
          width: size,
          height: size,
          objectFit: 'contain',
          borderRadius: 8,
          display: 'block',
          flexShrink: 0,
        }}
      />
    );
  }

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 36 36"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      style={{ flexShrink: 0, display: 'block' }}
      aria-hidden="true"
    >
      <rect width="36" height="36" rx="9" fill="#1E3A8A" />
      <rect x="14.5" y="7" width="7" height="3.8" rx="1.2" stroke="#FFFFFF" strokeWidth="1.8" />
      <path
        d="M15.5 11V13.5H20.5V11"
        stroke="#93C5FD"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M13 13.5H23L26 17.5V26C26 27.4 24.9 28.5 23.5 28.5H12.5C11.1 28.5 10 27.4 10 26V17.5L13 13.5Z"
        stroke="#FFFFFF"
        strokeWidth="2"
        strokeLinejoin="round"
      />
      <path
        d="M18 17.4L21 21L18 24.6L15 21L18 17.4Z"
        stroke="#93C5FD"
        strokeWidth="1.7"
        strokeLinejoin="round"
      />
      <path
        d="M26 9L26.7 10.5L28.2 11.2L26.7 11.9L26 13.4L25.3 11.9L23.8 11.2L25.3 10.5Z"
        fill="#93C5FD"
      />
    </svg>
  );
}

export function BrandLogo({
  appName = 'Rabeeh',
  subtitle = 'Perfumes & Gifts',
  logoSrc = '',
  size = 30,
}) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: 10, minWidth: 0 }}>
      <BrandMark size={size} logoSrc={logoSrc} />
      <div style={{ lineHeight: 1.15, minWidth: 0 }}>
        <div
          style={{
            fontWeight: 700,
            fontSize: size > 32 ? 18 : 15.5,
            letterSpacing: '0.02em',
            color: '#0f172a',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
        >
          {appName || 'Rabeeh'}
        </div>
        <div
          style={{
            fontSize: 10.5,
            color: '#64748b',
            fontWeight: 500,
            letterSpacing: '0.02em',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap',
          }}
        >
          {subtitle || 'Perfumes & Gifts'}
        </div>
      </div>
    </div>
  );
}
