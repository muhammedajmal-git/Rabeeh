export const REPORT_TYPES = [
  {
    group: 'Product Reports',
    items: [
      { value: 'product_list', label: 'Complete Product List' },
      { value: 'category_products', label: 'Category-wise Product Report' },
      { value: 'product_prices', label: 'Product Price Report' },
      { value: 'low_stock', label: 'Low Stock Report' },
    ],
  },
  {
    group: 'Stock Reports',
    items: [
      { value: 'current_stock', label: 'Current Stock Report' },
      { value: 'stock_valuation', label: 'Stock Valuation Report' },
      { value: 'stock_movement', label: 'Stock Movement Report' },
    ],
  },
  {
    group: 'Sales Reports',
    items: [
      { value: 'daily_sales', label: 'Daily Sales Report' },
      { value: 'weekly_sales', label: 'Weekly Sales Report' },
      { value: 'monthly_sales', label: 'Monthly Sales Report' },
      { value: 'yearly_sales', label: 'Yearly Sales Report' },
      { value: 'invoice_sales', label: 'Invoice-wise Sales Report' },
      { value: 'category_sales', label: 'Category-wise Sales Report' },
    ],
  },
  {
    group: 'Purchase / Valuation',
    items: [
      { value: 'purchase_valuation', label: 'Purchase / Stock Value Report' },
    ],
  },
];

export const DASHBOARD_PRESETS = [
  { value: 'today', label: 'Today' },
  { value: 'week', label: 'This Week' },
  { value: 'month', label: 'This Month' },
  { value: 'year', label: 'This Year' },
  { value: 'custom', label: 'Custom Range' },
];
