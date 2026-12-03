import { describe, expect, it } from "vitest";
import { noticeTone, resultNotices } from "./resultNotices";
import { examples } from "./solverClient";

const noticesOf = (id: string) => {
  const example = examples.find((item) => item.id === id)!;
  return resultNotices(example.problem, example.response);
};

describe("avisos del resultado", () => {
  it("un problema con solución única no tiene avisos", () => {
    expect(noticesOf("wyndor")).toEqual([]);
  });

  it("explica por qué no hay solución con un error", () => {
    const [infeasible] = noticesOf("infactible");
    expect(infeasible.kind).toBe("infeasible");
    expect(noticeTone(infeasible)).toBe("error");

    const [unbounded] = noticesOf("no-acotado");
    expect(unbounded.kind).toBe("unbounded");
    expect(noticeTone(unbounded)).toBe("error");
  });

  it("advierte óptimos múltiples y degeneración como información", () => {
    const multiple = noticesOf("multiples");
    expect(multiple.map((notice) => notice.kind)).toContain("multiple-segment");
    expect(multiple.every((notice) => noticeTone(notice) === "info")).toBe(true);

    expect(noticesOf("degenerado").map((notice) => notice.kind)).toContain("degenerate-final");
  });

  it("si un método falla, los avisos salen del otro y no mencionan la falla", () => {
    const example = examples.find((item) => item.id === "infactible")!;
    const complete = resultNotices(example.problem, example.response);
    for (const failed of [{ bigM: null }, { revised: null }]) {
      const response = { ...example.response, ...failed, comparison: null };
      expect(resultNotices(example.problem, response)).toEqual(complete);
    }
  });
});
