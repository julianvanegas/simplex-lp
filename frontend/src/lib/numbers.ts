import type { BigMValue, Rational } from "./contract";

export type NumberFormat = "fraction" | "decimal";

const MINUS = "−";

export function toNumber(value: Rational): number {
  const [p, q = "1"] = value.split("/");
  return Number(p) / Number(q);
}

export function isZero(value: Rational): boolean {
  return toNumber(value) === 0;
}

export function negate(value: Rational): Rational {
  if (isZero(value)) return "0";
  return value.startsWith("-") ? value.slice(1) : `-${value}`;
}

/**
 * Número tal como se escribe en el formulario: exacto, sin redondear, con coma decimal (0,5) y el signo - del teclado.
 * Es el formato que vuelve a leer `parseNumber`.
 */
export function formatInput(value: number): string {
  return String(value).replace(".", ",");
}

export function formatDecimal(value: number, maxDigits = 4): string {
  const text = new Intl.NumberFormat("es-CO", {
    maximumFractionDigits: maxDigits,
    useGrouping: false,
  }).format(value);
  const clean = text.replace("-", MINUS);
  return /^−0(,0*)?$/.test(clean) ? "0" : clean;
}

/** Racional para mostrar: la fracción exacta o un decimal de hasta 4 cifras, con signo menos tipográfico. */
export function formatRational(value: Rational, format: NumberFormat): string {
  if (format === "decimal") return formatDecimal(toNumber(value));
  return value.replace("-", MINUS);
}

function formatMTerm(m: Rational, format: NumberFormat): string {
  if (m === "1") return "M";
  if (m === "-1") return `${MINUS}M`;
  const text = formatRational(m, format);
  return format === "fraction" && m.includes("/") ? `${text} M` : `${text}M`;
}

/** Valor c + m·M para mostrar, con el término en M primero ("2M − 3"); sin M, solo c. */
export function formatBigM(value: BigMValue, format: NumberFormat): string {
  const hasM = !isZero(value.m);
  const hasC = !isZero(value.c);
  if (!hasM) return formatRational(value.c, format);
  const mText = formatMTerm(value.m, format);
  if (!hasC) return mText;
  const negative = value.c.startsWith("-");
  const cText = formatRational(negative ? negate(value.c) : value.c, format);
  return `${mText} ${negative ? MINUS : "+"} ${cText}`;
}

export function negateBigM(value: BigMValue): BigMValue {
  return { c: negate(value.c), m: negate(value.m) };
}

/** Números del informe de sensibilidad: fracción o decimal según la preferencia, y ∞ cuando el rango no tiene límite. */
export function formatSensitivity(value: Rational | null, format: NumberFormat): string {
  return value === null ? "∞" : formatRational(value, format);
}
