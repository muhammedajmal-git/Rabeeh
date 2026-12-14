import { BrandMark } from './Logo';
import { formatCurrency, formatDate, formatQuantity } from '../utils/formatters';

export function InvoicePrintTemplate({ invoice, settings, paperSize = 'A4' }) {
  if (!invoice) return null;

  const appName = settings?.general?.application_name || 'Rabeeh';
  const rawBizName = settings?.business?.business_name || 'Perfumes & Gifts';
  const isDescriptorOnly = rawBizName.toLowerCase() === 'perfumes & gifts';
  const primaryTitle = isDescriptorOnly ? appName : rawBizName || appName;
  const secondarySubtitle = isDescriptorOnly
    ? rawBizName
    : rawBizName.toLowerCase() === appName.toLowerCase()
    ? ''
    : appName;
  const address = settings?.business?.business_address || '';
  const phone = settings?.business?.phone_number || '';
  const email = settings?.business?.email || '';
  const logoSrc = settings?.business?.business_logo || settings?.general?.application_logo || '';
  const items = invoice.items || [];

  if (paperSize === 'THERMAL_80MM') {
    return (
      <div className="invoice-sheet-thermal">
        <div style={{ textAlign: 'center', marginBottom: 6 }}>
          <div style={{ display: 'flex', justifyContent: 'center', marginBottom: 4 }}>
            <BrandMark size={28} logoSrc={logoSrc} />
          </div>
          <div style={{ fontWeight: 700, fontSize: 13 }}>{primaryTitle}</div>
          {secondarySubtitle && <div style={{ fontSize: 10, color: '#334155' }}>{secondarySubtitle}</div>}
          {address && <div style={{ fontSize: 10, marginTop: 2 }}>{address}</div>}
          {(phone || email) && (
            <div style={{ fontSize: 10 }}>
              {[phone, email].filter(Boolean).join(' • ')}
            </div>
          )}
        </div>

        <hr className="thermal-divider" />
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10.5 }}>
          <span>
            <strong>Inv:</strong> {invoice.invoice_number}
          </span>
          <span>{formatDate(invoice.invoice_date, settings, true)}</span>
        </div>
        <div style={{ fontSize: 10.5, marginTop: 2 }}>
          <strong>Customer:</strong> {invoice.customer_name || 'Walk-in Customer'}
          {invoice.customer_phone ? ` (${invoice.customer_phone})` : ''}
        </div>
        {invoice.status === 'cancelled' && (
          <div style={{ fontWeight: 700, textAlign: 'center', marginTop: 4 }}>*** CANCELLED INVOICE ***</div>
        )}
        <hr className="thermal-divider" />

        <table className="thermal-table">
          <thead>
            <tr>
              <th>Item</th>
              <th className="num">Qty</th>
              <th className="num">Rate</th>
              <th className="num">Amt</th>
            </tr>
          </thead>
          <tbody>
            {items.map((item, idx) => (
              <tr key={`${item.product_id}-${idx}`}>
                <td>
                  <div style={{ fontWeight: 500 }}>{item.product_name}</div>
                  {item.discount > 0 && (
                    <div style={{ fontSize: 9.5 }}>Disc: -{formatCurrency(item.discount, settings)}</div>
                  )}
                </td>
                <td className="num">
                  {formatQuantity(item.quantity, item.unit_symbol, item.allow_decimal)}
                </td>
                <td className="num">{formatCurrency(item.unit_rate, settings)}</td>
                <td className="num">{formatCurrency(item.line_total, settings)}</td>
              </tr>
            ))}
          </tbody>
        </table>

        <hr className="thermal-divider" />
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10.5 }}>
          <span>Subtotal</span>
          <span className="tabular-nums">{formatCurrency(invoice.subtotal, settings)}</span>
        </div>
        {Number(invoice.invoice_discount || 0) > 0 && (
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10.5 }}>
            <span>Discount</span>
            <span className="tabular-nums">-{formatCurrency(invoice.invoice_discount, settings)}</span>
          </div>
        )}
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            fontSize: 12.5,
            fontWeight: 700,
            marginTop: 4,
            paddingTop: 4,
            borderTop: '1px dashed #000',
          }}
        >
          <span>GRAND TOTAL</span>
          <span className="tabular-nums">{formatCurrency(invoice.grand_total, settings)}</span>
        </div>

        <hr className="thermal-divider" />
        <div style={{ fontSize: 10, display: 'flex', justifyContent: 'space-between' }}>
          <span>Mode: {invoice.payment_mode_name || 'Cash'}</span>
          <span>Status: {String(invoice.payment_status || 'paid').toUpperCase()}</span>
        </div>
        {invoice.notes && <div style={{ fontSize: 9.5, marginTop: 4 }}>Note: {invoice.notes}</div>}
        <div style={{ textAlign: 'center', marginTop: 8, fontSize: 10 }}>
          Thank you for your business!
          {invoice.print_count > 1 ? ` • Reprint #${invoice.print_count}` : ''}
        </div>
      </div>
    );
  }

  return (
    <div className="invoice-sheet-a4">
      <div className="invoice-a4-header">
        <div style={{ display: 'flex', gap: 14, alignItems: 'flex-start' }}>
          <BrandMark size={44} logoSrc={logoSrc} />
          <div>
            <div style={{ fontSize: 18, fontWeight: 700, color: '#0f172a' }}>{primaryTitle}</div>
            {secondarySubtitle && (
              <div style={{ fontSize: 12, color: '#475569', fontWeight: 500 }}>{secondarySubtitle}</div>
            )}
            {address && <div style={{ fontSize: 12, color: '#475569', marginTop: 3 }}>{address}</div>}
            {(phone || email) && (
              <div style={{ fontSize: 12, color: '#475569' }}>
                {[phone && `Ph: ${phone}`, email].filter(Boolean).join('  •  ')}
              </div>
            )}
          </div>
        </div>

        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 20, fontWeight: 700, letterSpacing: '0.04em', color: '#1e3a8a' }}>
            INVOICE
          </div>
          <div className="tabular-nums" style={{ fontSize: 13.5, fontWeight: 600, marginTop: 4 }}>
            {invoice.invoice_number}
          </div>
          <div style={{ fontSize: 12, color: '#475569', marginTop: 2 }}>
            Date: {formatDate(invoice.invoice_date, settings, true)}
          </div>
          {invoice.status === 'cancelled' && (
            <div style={{ marginTop: 4, fontWeight: 700, color: '#dc2626', fontSize: 12 }}>
              CANCELLED
            </div>
          )}
          {invoice.print_count > 1 && (
            <div style={{ fontSize: 11, color: '#64748b', marginTop: 2 }}>
              Reprint Copy (#{invoice.print_count})
            </div>
          )}
        </div>
      </div>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
          gap: 16,
          padding: '10px 12px',
          background: '#f8fafc',
          border: '1px solid #e2e8f0',
          borderRadius: 6,
          marginBottom: 14,
        }}
      >
        <div>
          <div style={{ fontSize: 11, textTransform: 'uppercase', color: '#64748b', fontWeight: 600 }}>
            Billed To
          </div>
          <div style={{ fontWeight: 600, fontSize: 13.5, marginTop: 2 }}>
            {invoice.customer_name || 'Walk-in Customer'}
          </div>
          {invoice.customer_phone && (
            <div style={{ fontSize: 12, color: '#475569' }}>Phone: {invoice.customer_phone}</div>
          )}
        </div>
        <div style={{ textAlign: 'right' }}>
          <div style={{ fontSize: 11, textTransform: 'uppercase', color: '#64748b', fontWeight: 600 }}>
            Payment Details
          </div>
          <div style={{ fontSize: 12.5, marginTop: 2 }}>
            Mode: <strong>{invoice.payment_mode_name || 'Cash'}</strong>
          </div>
          <div style={{ fontSize: 12.5 }}>
            Payment Status: <strong>{String(invoice.payment_status || 'paid').toUpperCase()}</strong>
          </div>
          <div style={{ fontSize: 11.5, color: '#475569' }}>
            Pricing Mode: {invoice.wholesale_rate_enabled ? 'Wholesale Rate (ON)' : 'Retail Rate (OFF)'}
          </div>
        </div>
      </div>

      <table className="invoice-a4-table">
        <thead>
          <tr>
            <th style={{ width: 34 }}>#</th>
            <th>Product</th>
            <th>Unit</th>
            <th className="num">Qty</th>
            <th className="num">Rate</th>
            <th className="num">Discount</th>
            <th className="num">Amount</th>
          </tr>
        </thead>
        <tbody>
          {items.map((item, idx) => (
            <tr key={`${item.product_id}-${idx}`}>
              <td>{idx + 1}</td>
              <td>
                <div style={{ fontWeight: 600 }}>{item.product_name}</div>
                {item.product_code && (
                  <div style={{ fontSize: 11, color: '#64748b' }}>SKU: {item.product_code}</div>
                )}
              </td>
              <td>{item.unit_symbol || '—'}</td>
              <td className="num">
                {formatQuantity(item.quantity, '', item.allow_decimal)}
              </td>
              <td className="num">{formatCurrency(item.unit_rate, settings)}</td>
              <td className="num">{formatCurrency(item.discount || 0, settings)}</td>
              <td className="num" style={{ fontWeight: 600 }}>
                {formatCurrency(item.line_total, settings)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginTop: 18 }}>
        <div style={{ maxWidth: '54%', fontSize: 12, color: '#475569' }}>
          {invoice.notes && (
            <>
              <div style={{ fontWeight: 600, color: '#0f172a', marginBottom: 3 }}>Notes</div>
              <div>{invoice.notes}</div>
            </>
          )}
        </div>

        <div style={{ width: 250 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', padding: '5px 0', fontSize: 12.5 }}>
            <span style={{ color: '#475569' }}>Subtotal</span>
            <span className="tabular-nums">{formatCurrency(invoice.subtotal, settings)}</span>
          </div>
          <div style={{ display: 'flex', justifyContent: 'space-between', padding: '5px 0', fontSize: 12.5 }}>
            <span style={{ color: '#475569' }}>Invoice Discount</span>
            <span className="tabular-nums">-{formatCurrency(invoice.invoice_discount || 0, settings)}</span>
          </div>
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              padding: '9px 0',
              marginTop: 4,
              borderTop: '2px solid #0f172a',
              fontSize: 15,
              fontWeight: 700,
            }}
          >
            <span>Grand Total</span>
            <span className="tabular-nums">{formatCurrency(invoice.grand_total, settings)}</span>
          </div>
        </div>
      </div>

      <div
        style={{
          marginTop: 38,
          paddingTop: 12,
          borderTop: '1px solid #e2e8f0',
          display: 'flex',
          justifyContent: 'space-between',
          fontSize: 11.5,
          color: '#64748b',
        }}
      >
        <span>Generated by {appName}</span>
        <span>Authorized Signature</span>
      </div>
    </div>
  );
}
