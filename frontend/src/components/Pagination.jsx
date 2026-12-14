import { ChevronLeft, ChevronRight } from 'lucide-react';

export function Pagination({ meta, onPageChange }) {
  if (!meta || meta.total <= meta.limit) return null;

  const { page, total_pages, total, limit } = meta;
  const start = (page - 1) * limit + 1;
  const end = Math.min(total, page * limit);

  return (
    <div className="pagination-bar no-print">
      <div>
        Showing <strong className="tabular-nums">{start}</strong>–
        <strong className="tabular-nums">{end}</strong> of{' '}
        <strong className="tabular-nums">{total}</strong> records
      </div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={!meta.has_prev}
          onClick={() => onPageChange(page - 1)}
        >
          <ChevronLeft size={14} /> Previous
        </button>
        <span className="tabular-nums" style={{ fontSize: 12.5 }}>
          Page {page} of {total_pages}
        </span>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={!meta.has_next}
          onClick={() => onPageChange(page + 1)}
        >
          Next <ChevronRight size={14} />
        </button>
      </div>
    </div>
  );
}
