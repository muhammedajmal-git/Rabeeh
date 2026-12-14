import { formatCurrency } from '../utils/formatters';

export function SalesBarChart({ series = [], settings }) {
  if (!series.length) {
    return (
      <div style={{ padding: '36px 12px', textAlign: 'center', color: 'var(--text-muted)', fontSize: 13 }}>
        No completed sales recorded in the selected date range.
      </div>
    );
  }

  const maxSales = Math.max(...series.map((d) => Number(d.sales || 0)), 1);
  const visible = series.slice(-14);
  const minTrackWidth = visible.length > 7 ? visible.length * 36 : 0;

  return (
    <div className="chart-scroll-x">
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12, minWidth: minTrackWidth || 'auto' }}>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${visible.length}, minmax(26px, 1fr))`,
            gap: 10,
            alignItems: 'end',
            height: 180,
            paddingTop: 18,
            borderBottom: '1px solid var(--border-color)',
          }}
        >
          {visible.map((item) => {
            const pct = Math.max(6, Math.round((Number(item.sales || 0) / maxSales) * 100));
            return (
              <div
                key={item.label}
                title={`${item.label}: ${formatCurrency(item.sales, settings)} (${item.invoices} invoices)`}
                style={{
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'flex-end',
                  height: '100%',
                  gap: 6,
                }}
              >
                <div
                  style={{
                    width: '100%',
                    maxWidth: 34,
                    height: `${pct}%`,
                    background: '#1e3a8a',
                    borderRadius: '5px 5px 0 0',
                    transition: 'height 0.2s ease',
                  }}
                />
              </div>
            );
          })}
        </div>
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${visible.length}, minmax(26px, 1fr))`,
            gap: 10,
          }}
        >
          {visible.map((item) => (
            <div
              key={`${item.label}-lbl`}
              style={{
                fontSize: 11,
                color: 'var(--text-muted)',
                textAlign: 'center',
                whiteSpace: 'nowrap',
                overflow: 'hidden',
                textOverflow: 'ellipsis',
              }}
            >
              {item.label}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function StockValuationChart({ stockOverview, settings }) {
  if (!stockOverview) return null;
  const rows = [
    { label: 'Purchase Value', value: stockOverview.purchase_value || 0, color: '#475569' },
    { label: 'Retail Value', value: stockOverview.retail_value || 0, color: '#1e3a8a' },
    { label: 'MRP Value', value: stockOverview.mrp_value || 0, color: '#059669' },
  ];
  const maxVal = Math.max(...rows.map((r) => r.value), 1);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
      {rows.map((row) => {
        const pct = Math.round((row.value / maxVal) * 100);
        return (
          <div key={row.label} style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 13 }}>
              <span style={{ color: 'var(--text-secondary)', fontWeight: 500 }}>{row.label}</span>
              <span className="tabular-nums" style={{ fontWeight: 600 }}>
                {formatCurrency(row.value, settings)}
              </span>
            </div>
            <div style={{ height: 9, background: 'var(--bg-subtle)', borderRadius: 99, overflow: 'hidden' }}>
              <div
                style={{
                  width: `${row.value > 0 ? Math.max(pct, 3) : 0}%`,
                  height: '100%',
                  background: row.color,
                  borderRadius: 99,
                }}
              />
            </div>
          </div>
        );
      })}

      <div
        style={{
          marginTop: 4,
          paddingTop: 14,
          borderTop: '1px solid var(--border-color)',
          display: 'grid',
          gridTemplateColumns: 'repeat(3, 1fr)',
          gap: 10,
          textAlign: 'center',
        }}
      >
        <div>
          <div className="tabular-nums" style={{ fontSize: 18, fontWeight: 700, color: 'var(--success)' }}>
            {stockOverview.in_stock_count || 0}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>Healthy Stock</div>
        </div>
        <div>
          <div className="tabular-nums" style={{ fontSize: 18, fontWeight: 700, color: 'var(--warning)' }}>
            {stockOverview.low_stock_count || 0}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>Low Stock</div>
        </div>
        <div>
          <div className="tabular-nums" style={{ fontSize: 18, fontWeight: 700, color: 'var(--danger)' }}>
            {stockOverview.out_of_stock_count || 0}
          </div>
          <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>Out of Stock</div>
        </div>
      </div>
    </div>
  );
}

export function CategoryDistributionList({ categories = [], settings }) {
  if (!categories.length) {
    return (
      <div style={{ padding: '28px 12px', textAlign: 'center', color: 'var(--text-muted)', fontSize: 13 }}>
        Add products to view category-wise distribution.
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
      {categories.map((cat) => (
        <div key={cat.category_id} style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: '4px 10px', fontSize: 13 }}>
            <span style={{ fontWeight: 500, color: 'var(--text-primary)' }}>{cat.category_name}</span>
            <span className="tabular-nums" style={{ fontSize: 12.5, color: 'var(--text-secondary)' }}>
              {cat.product_count} products ({cat.share_percent}%) •{' '}
              <strong>{formatCurrency(cat.stock_retail_value, settings)}</strong>
            </span>
          </div>
          <div style={{ height: 7, background: 'var(--bg-subtle)', borderRadius: 99, overflow: 'hidden' }}>
            <div
              style={{
                width: `${Math.max(cat.share_percent, 2)}%`,
                height: '100%',
                background: '#1e3a8a',
                borderRadius: 99,
              }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}
