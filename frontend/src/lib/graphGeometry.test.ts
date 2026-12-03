import { describe, expect, it } from "vitest";
import { lineInBox, ticks, viewBox } from "./graphGeometry";

describe("geometría del gráfico", () => {
  it("recorta una recta inclinada a los bordes del área", () => {
    // x + y = 4 dentro de [0, 10] × [0, 10]: va de (0, 4) a (4, 0).
    expect(lineInBox(1, 1, 4, 10, 10)).toEqual([[0, 4], [4, 0]]);
  });

  it("recorta rectas verticales y horizontales", () => {
    expect(lineInBox(1, 0, 3, 10, 8)).toEqual([[3, 0], [3, 8]]);
    expect(lineInBox(0, 2, 6, 10, 8)).toEqual([[0, 3], [10, 3]]);
  });

  it("devuelve null si la recta no cruza el área o solo la toca en un punto", () => {
    expect(lineInBox(1, 1, 30, 10, 10)).toBeNull();
    expect(lineInBox(1, 1, 0, 10, 10)).toBeNull();
  });

  it("pone marcas redondas de 1, 2 o 5 por una potencia de 10", () => {
    expect(ticks(12)).toEqual([0, 2, 4, 6, 8, 10, 12]);
    expect(ticks(7)).toEqual([0, 2, 4, 6]);
    expect(ticks(0.9).map((tick) => Number(tick.toFixed(6)))).toEqual([0, 0.2, 0.4, 0.6, 0.8]);
    expect(ticks(55)).toEqual([0, 10, 20, 30, 40, 50]);
  });

  it("usa el área del Solver cuando existe", () => {
    expect(viewBox([7, 9], [[100, 100]])).toEqual({ maxX: 7, maxY: 9 });
  });

  it("sin área del Solver abarca los puntos con margen y ejes proporcionados", () => {
    const { maxX, maxY } = viewBox(null, [[4, 6], [2, 1]]);
    expect(maxX).toBeCloseTo(4.6);
    expect(maxY).toBeCloseTo(6.9);
    const flat = viewBox(null, [[10, 0]]);
    expect(flat.maxX).toBeCloseTo(11.5);
    expect(flat.maxY).toBeCloseTo(6.9);
  });
});
