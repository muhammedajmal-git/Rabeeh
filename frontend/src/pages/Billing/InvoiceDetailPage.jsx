import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ArrowLeft, Ban, Pencil, Printer } from 'lucide-react';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { InvoicePrintTemplate } from '../../components/InvoicePrintTemplate';
import { ErrorBanner, LoadingState } from '../../components/StateFeedback';
import { StatusBadge } from '../../components/StatusBadge';
import { useSettings } from '../../hooks/useSettings';
import { useToast } from '../../hooks/useToast';
import { billingService } from '../../services/billingService';
import { extractErrorMessage, formatCurrency } from '../../utils/formatters';

export function InvoiceDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { settings } = useSettings();
  const { showToast } = useToast();

  const [invoice, setInvoice] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [paperSize, setPaperSize] = useState(settings?.invoice?.default_paper_size || 'A4');
  const [cancelOpen, setCancelOpen] = useState(false);
  const [cancelling, setCancelling] = useState(false);

  const loadInvoice = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await billingService.getInvoice(id);
      setInvoice(data);
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    loadInvoice();
  }, [loadInvoice]);

  const handlePrint = async (size) => {
    setPaperSize(size);
    try {
      const updated = await billingService.markReprinted(id);
      setInvoice(updated);
    } catch {
      // Non-fatal
    }
    setTimeout(() => window.print(), 100);
  };

  const handleCancel = async () => {
    setCancelling(true);
    try {
      const updated = await billingService.cancelInvoice(id, 'Cancelled from invoice view');
      setInvoice(updated);
      setCancelOpen(false);
      showToast('Invoice cancelled and stock restored.');
    } catch (err) {
      showToast(extractErrorMessage(err), 'error');
    } finally {
      setCancelling(false);
    }
  };

  if (loading) return <LoadingState message="Loading invoice..." />;
  if (error) return <ErrorBanner message={error} onRetry={loadInvoice} />;
  if (!invoice) return null;

  return (
    <div>
      <div className="page-header no-print">
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <h2 className="mono">{invoice.invoice_number}</h2>
            <StatusBadge
              status={invoice.status}
              label={invoice.status === 'cancelled' ? 'Cancelled' : 'Completed'}
            />
            <StatusBadge
              status={invoice.wholesale_rate_enabled ? 'wholesale' : 'neutral'}
              label={invoice.wholesale_rate_enabled ? 'Wholesale Rate ON' : 'Retail Rate OFF'}
            />
          </div>
          <p className="page-subtitle">
            Total: <strong>{formatCurrency(invoice.grand_total, settings)}</strong> • Printed{' '}
            {invoice.print_count || 0} time(s)
          </p>
        </div>

        <div className="header-actions">
          <Link to="/billing?tab=history" className="btn btn-secondary">
            <ArrowLeft size={15} /> Back to History
          </Link>
          {invoice.status !== 'cancelled' && (
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => navigate(`/billing?edit=${invoice.id}`)}
            >
              <Pencil size={15} /> Edit Invoice
            </button>
          )}
          <button type="button" className="btn btn-secondary" onClick={() => handlePrint('THERMAL_80MM')}>
            <Printer size={15} /> Print 80mm
          </button>
          <button type="button" className="btn btn-primary" onClick={() => handlePrint('A4')}>
            <Printer size={15} /> {invoice.print_count > 0 ? 'Reprint A4' : 'Print A4'}
          </button>
          {invoice.status !== 'cancelled' && (
            <button type="button" className="btn btn-danger-outline" onClick={() => setCancelOpen(true)}>
              <Ban size={15} /> Cancel
            </button>
          )}
        </div>
      </div>

      <div className="card no-print" style={{ marginBottom: 16 }}>
        <div className="card-header">
          <h3 className="card-title">Printable Invoice Preview</h3>
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              type="button"
              className={`btn btn-sm ${paperSize === 'A4' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setPaperSize('A4')}
            >
              A4 Layout
            </button>
            <button
              type="button"
              className={`btn btn-sm ${paperSize === 'THERMAL_80MM' ? 'btn-primary' : 'btn-secondary'}`}
              onClick={() => setPaperSize('THERMAL_80MM')}
            >
              Thermal 80mm
            </button>
          </div>
        </div>
      </div>

      <div className="print-preview-shell">
        <InvoicePrintTemplate invoice={invoice} settings={settings} paperSize={paperSize} />
      </div>

      <ConfirmDialog
        isOpen={cancelOpen}
        onClose={() => setCancelOpen(false)}
        onConfirm={handleCancel}
        loading={cancelling}
        title="Cancel Invoice"
        confirmLabel="Cancel & Restore Stock"
        message={`Cancel invoice ${invoice.invoice_number}? Stock quantities for all line items will be automatically restored.`}
      />
    </div>
  );
}
