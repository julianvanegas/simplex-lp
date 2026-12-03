/** Ícono del Asistente IA: un robot de contorno que toma el color del texto. */
export function RobotIcon({ size = 18 }: { size?: number }) {
  return (
    <svg
      viewBox="0 0 24 24"
      width={size}
      height={size}
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {/* Antena, cabeza, ojos, boca y orejas. */}
      <path d="M12 3v3" />
      <circle cx="12" cy="2.5" r="0.5" fill="currentColor" />
      <rect x="5" y="6" width="14" height="12" rx="2" />
      <path d="M9.5 11v1M14.5 11v1M9.5 15h5M3 11v3M21 11v3" />
    </svg>
  );
}
