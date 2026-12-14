import { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { BarChart3, FileDown, FileSpreadsheet, Filter, Printer } from 'lucide-react';
import { EmptyState, ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { masterService } from '../../services/masterService';
import { productService } from '../../services/productService';
import { reportService } from '../../services/reportService';
import { REPORT_TYPES } from '../../utils/constants';
import {
  extractErrorMessage,
  formatCurrency,
  formatDate,
  formatNumber,
} from '../../utils/formatters';

export function ReportsPage() {
  const { settings } = useSettings();
  const { showToast } = useToast();
  const [searchParams, setSearchParams] = useSearchParams();

  const [reportType, setReportType] = useState(searchParams.get('type') || 'product_list');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [productId, setProductId] = useState('');
  const [invoiceNumber, setInvoiceNumber] = useState('');

  const [categories, setCategories] = useState([]);
  const [products, setProducts] = useState([]);
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([
      masterService.listCategories(),
      productService.list({ status: 'all', limit: 500, sort_by: 'name', sort_dir: 'asc' }),
    ])
      .then(([cats, prods]) => {
        setCategories(cats || []);
        setProducts(prods.items || []);
      })
      .catch(() => {});
  }, []);

  const buildParams = useCallback(() => {
    const p = { type: reportType };
    if (startDate) p.start_date = startDate;
    if (endDate) p.end_date = endDate;
    if (categoryId) p.category_id = categoryId;
    if (productId) p.product_id = productId;
    if (invoiceNumber.trim()) p.invoice_number = invoiceNumber.trim();
    return p;
  }, [reportType, startDate, endDate, categoryId, productId, invoiceNumber]);

  const loadReport = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await reportService.generateReport(buildParams());
      setReport(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [buildParams]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const handleReportTypeChange = (nextType) => {
    setReportType(nextType);
    setSearchParams({ type: nextType });
  };

  const handleExport = async (fmt) => {
    setExporting(fmt);
    try {
      await reportService.exportReport(buildParams(), fmt);
      showToast(`Exported ${fmt.toUpperCase()} report.`);
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setExporting('');
    }
  };

  const renderCell = (val, fmt) => {
    if (val === null || val === undefined || val === '') return '—';
    if (fmt === 'currency') return formatCurrency(val, settings);
    if (fmt === 'integer') return formatNumber(val, settings, 0);
    if (fmt === 'number') return formatNumber(val, settings, 3);
    if (fmt === 'datetime') return formatDate(val, settings, true);
    return String(val);
  };

  return (
    <div>
      <div className="page-header no-print">
        <div>
          <h2>Business Reports</h2>
          <p className="page-subtitle">
            Generate live reports from database records, print cleanly, or export to PDF and Excel.
          </p>
        </div>

        <div className="header-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => window.print()}
            disabled={!report}
          >
            <Printer size={15} /> Print Report
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => handleExport('xlsx')}
            disabled={Boolean(exporting) || !report}
          >
            <FileSpreadsheet size={15} /> {exporting === 'xlsx' ? 'Exporting...' : 'Export Excel'}
          </button>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => handleExport('pdf')}
            disabled={Boolean(exporting) || !report}
          >
            <FileDown size={15} /> {exporting === 'pdf' ? 'Exporting...' : 'Export PDF'}
          </button>
        </div>
      </div>

      {/* Report Selector & Filters */}
      <div className="card no-print" style={{ marginBottom: 20 }}>
        <div className="card-body" style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          <div className="form-grid-3">
            <div className="form-group">
              <label className="form-label" htmlFor="rep-type">
                Report Type
              </label>
              <select
                id="rep-type"
                className="form-select"
                value={reportType}
                onChange={(e) => handleReportTypeChange(e.target.value)}
              >
                {REPORT_TYPES.map((grp) => (
                  <optgroup key={grp.group} label={grp.group}>
                    {grp.items.map((item) => (
                      <option key={item.value} value={item.value}>
                        {item.label}
                      </option>
                    ))}
                  </optgroup>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="rep-start">
                Start Date
              </label>
              <input
                id="rep-start"
                type="date"
                className="form-control"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="rep-end">
                End Date
              </label>
              <input
                id="rep-end"
                type="date"
                className="form-control"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="rep-cat">
                Category Filter
              </label>
              <select
                id="rep-cat"
                className="form-select"
                value={categoryId}
                onChange={(e) => setCategoryId(e.target.value)}
              >
                <option value="">All Categories</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="rep-prod">
                Product Filter
              </label>
              <select
                id="rep-prod"
                className="form-select"
                value={productId}
                onChange={(e) => setProductId(e.target.value)}
              >
                <option value="">All Products</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name} ({p.product_code})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="rep-inv">
                Invoice Number
              </label>
              <input
                id="rep-inv"
                type="text"
                className="form-control mono"
                placeholder="e.g., STK-2026-0001"
                value={invoiceNumber}
                onChange={(e) => setInvoiceNumber(e.target.value)}
              />
            </div>
          </div>

          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'flex-end', gap: 8 }}>
            <button
              type="button"
              className="btn btn-secondary btn-sm"
              onClick={() => {
                setStartDate('');
                setEndDate('');
                setCategoryId('');
                setProductId('');
                setInvoiceNumber('');
              }}
            >
              Reset Filters
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={loadReport}>
              <Filter size={14} /> View Report
            </button>
          </div>
        </div>
      </div>

      <ErrorBanner message={error} onRetry={loadReport} />

      {loading ? (
        <LoadingState message="Generating report..." />
      ) : report ? (
        <div className="card">
          <div className="card-header" style={{ flexWrap: 'wrap', gap: 10 }}>
            <div>
              <div style={{ fontSize: 11.5, color: 'var(--text-muted)', fontWeight: 500 }}>
                {settings?.business?.business_name || settings?.general?.application_name || 'Rabeeh'}
              </div>
              <h3 className="card-title" style={{ fontSize: 16, marginTop: 2 }}>
                {report.title}
              </h3>
            </div>
            <span style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Generated: {formatDate(report.generated_at, settings, true)}
            </span>
          </div>

          {report.summary?.length > 0 && (
            <div
              style={{
                display: 'flex',
                flexWrap: 'wrap',
                gap: 20,
                padding: '14px 20px',
                background: 'var(--bg-subtle)',
                borderBottom: '1px solid var(--border-color)',
              }}
            >
              {report.summary.map((s) => (
                <div key={s.label}>
                  <div style={{ fontSize: 11.5, color: 'var(--text-muted)' }}>{s.label}</div>
                  <div className="tabular-nums" style={{ fontSize: 16, fontWeight: 700, color: 'var(--text-primary)' }}>
                    {renderCell(s.value, s.format)}
                  </div>
                </div>
              ))}
            </div>
          )}

          {report.rows.length === 0 ? (
            <EmptyState
              icon={BarChart3}
              title="No data for selected criteria"
              description="Adjust your filters or add records to populate this report."
            />
          ) : (
            <div className="table-responsive">
              <table className="data-table data-table-wide">
                <thead>
                  <tr>
                    {report.columns.map((col) => (
                      <th key={col.key} className={col.align === 'right' ? 'align-right' : ''}>
                        {col.label}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {report.rows.map((row, idx) => (
                    <tr key={idx}>
                      {report.columns.map((col) => {
                        const isCompactCell =
                          ['currency', 'integer', 'number', 'datetime'].includes(col.format) ||
                          ['product_id', 'invoice_number', 'unit_symbol', 'status', 'stock_state', 'payment_status'].includes(col.key);
                        const alignCls = col.align === 'right' ? 'align-right tabular-nums' : '';
                        const wrapCls = isCompactCell ? 'cell-nowrap' : 'cell-text';
                        return (
                          <td
                            key={col.key}
                            className={`${alignCls} ${wrapCls}`.trim()}
                          >
                            {renderCell(row[col.key], col.format)}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      ) : null}
    </div>
  );
}
