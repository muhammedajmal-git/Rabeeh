/**
 * Indian Rupee currency, number, quantity, and date formatters synced with App Settings.
 */

export function formatCurrency(amount, settings = null) {
  const num = Number(amount || 0);
  const symbol = settings?.general?.currency_symbol || '₹';
  const locale = settings?.general?.number_format || 'en-IN';
  const absFormatted = new Intl.NumberFormat(locale, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Math.abs(num));
  return `${num < 0 ? '-' : ''}${symbol}${absFormatted}`;
}

export function formatNumber(value, settings = null, maxDecimals = 3) {
  const num = Number(value || 0);
  const locale = settings?.general?.number_format || 'en-IN';
  return new Intl.NumberFormat(locale, {
    minimumFractionDigits: 0,
    maximumFractionDigits: maxDecimals,
  }).format(num);
}

export function formatQuantity(value, unitSymbol = '', allowDecimal = true) {
  const num = Number(value || 0);
  const qtyText = allowDecimal
    ? Number(num.toFixed(3)).toString()
    : Math.round(num).toString();
  return unitSymbol ? `${qtyText} ${unitSymbol}` : qtyText;
}

export function formatDate(isoValue, settings = null, withTime = false) {
  if (!isoValue) return '—';
  const dt = new Date(isoValue);
  if (Number.isNaN(dt.getTime())) return String(isoValue);

  const fmt = settings?.general?.date_format || 'DD/MM/YYYY';
  const dd = String(dt.getDate()).padStart(2, '0');
  const mm = String(dt.getMonth() + 1).padStart(2, '0');
  const yyyy = dt.getFullYear();

  let datePart = `${dd}/${mm}/${yyyy}`;
  if (fmt === 'YYYY-MM-DD') datePart = `${yyyy}-${mm}-${dd}`;
  else if (fmt === 'MM/DD/YYYY') datePart = `${mm}/${dd}/${yyyy}`;

  if (!withTime) return datePart;
  const hh = String(dt.getHours()).padStart(2, '0');
  const min = String(dt.getMinutes()).padStart(2, '0');
  return `${datePart} ${hh}:${min}`;
}

export function toInputDate(date = new Date()) {
  const yyyy = date.getFullYear();
  const mm = String(date.getMonth() + 1).padStart(2, '0');
  const dd = String(date.getDate()).padStart(2, '0');
  return `${yyyy}-${mm}-${dd}`;
}

export function extractErrorMessage(err) {
  if (!err) return 'An unexpected error occurred.';
  if (err.response?.data?.error?.message) {
    return err.response.data.error.message;
  }
  if (err.response?.data?.detail) {
    return err.response.data.detail;
  }
  if (err.message) return err.message;
  return 'Request failed. Please try again.';
}
