/**
 * Geometría del método gráfico: área visible, rectas recortadas al área y marcas de los ejes.
 * Son funciones puras; el componente solo las dibuja. La región factible la calcula el Solver.
 */

export type Point = [number, number];

const EPSILON = 1e-9;

/** Tramo de la recta a·x + b·y = r que cae dentro del rectángulo [0, maxX] × [0, maxY], o null si no lo cruza. */
export function lineInBox(a: number, b: number, r: number, maxX: number, maxY: number): [Point, Point] | null {
  const candidates: Point[] = [];
  if (b !== 0) {
    candidates.push([0, r / b], [maxX, (r - a * maxX) / b]);
  }
  if (a !== 0) {
    candidates.push([r / a, 0], [(r - b * maxY) / a, maxY]);
  }
  const inside = candidates.filter(
    ([x, y]) => x >= -EPSILON && x <= maxX + EPSILON && y >= -EPSILON && y <= maxY + EPSILON,
  );
  if (inside.length < 2) return null;
  let best: [Point, Point] | null = null;
  let bestLength = -1;
  inside.forEach((p, i) => {
    inside.slice(i + 1).forEach((q) => {
      const length = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2;
      if (length > bestLength) {
        bestLength = length;
        best = [p, q];
      }
    });
  });
  return bestLength > EPSILON ? best : null;
}

/** Marcas "redondas" de un eje de 0 a max: pasos de 1, 2 o 5 por una potencia de 10, unas seis marcas. */
export function ticks(max: number): number[] {
  const rough = max / 6;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 5, 10].map((k) => k * power).find((candidate) => candidate >= rough) ?? power;
  const count = Math.floor(max / step + EPSILON);
  return Array.from({ length: count + 1 }, (_, index) => index * step);
}

/**
 * Área visible del gráfico. Usa la que envía el Solver; si no la hay, abarca todos los puntos
 * con un 15 % de margen y evita que un eje quede mucho más corto que el otro.
 */
export function viewBox(bounds: Point | null, points: Point[]): { maxX: number; maxY: number } {
  if (bounds) return { maxX: bounds[0], maxY: bounds[1] };
  let maxX = Math.max(1, ...points.map(([x]) => x)) * 1.15;
  let maxY = Math.max(1, ...points.map(([, y]) => y)) * 1.15;
  maxX = Math.max(maxX, maxY * 0.6);
  maxY = Math.max(maxY, maxX * 0.6);
  return { maxX, maxY };
}
