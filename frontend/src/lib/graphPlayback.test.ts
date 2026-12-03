import { describe, expect, it } from "vitest";
import { buildPlaybackSteps } from "./graphPlayback";
import { examples } from "./solverClient";

describe("reproducción del gráfico", () => {
  const stepsOf = (id: string) => {
    const example = examples.find((item) => item.id === id)!;
    return buildPlaybackSteps(example.problem, example.response);
  };
  const points = (id: string) => stepsOf(id).map((step) => [step.x1, step.x2]);

  it("recorre los vértices de cada iteración", () => {
    expect(points("wyndor")).toEqual([["0", "0"], ["0", "6"], ["2", "6"]]);
    expect(points("multiples").at(-1)).toEqual(["2", "6"]);
  });

  it("señala los puntos no factibles y Z con M", () => {
    const [first] = stepsOf("radioterapia");
    expect(first.artificials).toEqual(["R2", "R3"]);
    expect(first.z).toEqual({ c: "0", m: "12" });
    expect(stepsOf("radioterapia").at(-1)?.artificials).toEqual([]);
  });

  it("detecta los pivotes que no mueven el punto", () => {
    expect(stepsOf("ciclado-beale").some((step) => step.samePointAsNext)).toBe(true);
    expect(stepsOf("wyndor").some((step) => step.samePointAsNext)).toBe(false);
  });

  it("sin la Gran M recorre los mismos puntos con el simplex revisado", () => {
    for (const id of ["wyndor", "radioterapia", "ciclado-beale"]) {
      const example = examples.find((item) => item.id === id)!;
      const fromRevised = buildPlaybackSteps(example.problem, { ...example.response, bigM: null });
      expect(fromRevised).toEqual(stepsOf(id));
    }
  });
});
