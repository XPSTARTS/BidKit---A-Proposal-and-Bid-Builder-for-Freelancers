export interface CurrencyOption {
  code: string;
  symbol: string;
  label: string;
}

export const CURRENCY_OPTIONS: CurrencyOption[] = [
  { code: "USD", symbol: "$", label: "USD ($)" },
  { code: "AUTO", symbol: "AI", label: "AI Auto-Detect" },
  { code: "PKR", symbol: "PKR ", label: "PKR (Rs)" },
  { code: "INR", symbol: "₹", label: "INR (₹)" },
  { code: "EUR", symbol: "€", label: "EUR (€)" },
  { code: "GBP", symbol: "£", label: "GBP (£)" },
  { code: "AED", symbol: "AED ", label: "AED" },
  { code: "SAR", symbol: "SAR ", label: "SAR" },
  { code: "CAD", symbol: "CA$", label: "CAD (CA$)" },
  { code: "AUD", symbol: "A$", label: "AUD (A$)" },
];

const SYMBOL_MAP: Record<string, string> = {
  USD: "$",
  PKR: "PKR ",
  INR: "₹",
  EUR: "€",
  GBP: "£",
  AED: "AED ",
  SAR: "SAR ",
  CAD: "CA$",
  AUD: "A$",
};

export function getCurrencySymbol(code?: string | null): string {
  const normalized = (code || "USD").toUpperCase();
  return SYMBOL_MAP[normalized] ?? `${normalized} `;
}

export function formatCurrency(amount: number | string, code?: string | null): string {
  const num = Number(amount || 0);
  const symbol = getCurrencySymbol(code);
  return `${symbol}${num.toLocaleString()}`;
}