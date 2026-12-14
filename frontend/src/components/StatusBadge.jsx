export function StatusBadge({ status, label }) {
  const norm = String(status || '').toLowerCase();
  let cls = 'badge-neutral';

  if (['active', 'paid', 'completed', 'in_stock', 'on'].includes(norm)) {
    cls = 'badge-success';
  } else if (['low_stock', 'pending', 'partial', 'warning'].includes(norm)) {
    cls = 'badge-warning';
  } else if (['out_of_stock', 'cancelled', 'danger', 'inactive'].includes(norm)) {
    cls = 'badge-danger';
  } else if (['wholesale', 'accent'].includes(norm)) {
    cls = 'badge-accent';
  }

  return <span className={`badge ${cls}`}>{label || status}</span>;
}
