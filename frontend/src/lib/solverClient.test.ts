import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { serviceUrl, setServiceUrls } from "./serviceUrls";
import { SolveError, examples, solveProblem } from "./solverClient";
import { draftToProblem, problemToDraft, validateDraft } from "./validation";

describe("conexión con el servidor", () => {
  beforeAll(() => setServiceUrls({ solver: "http://solver.test", assistant: "http://assistant.test" }));

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  const reply = (status: number, body: unknown) =>
    vi.fn().mockImplementation(async () => new Response(JSON.stringify(body), { status }));
  const unsaved = () => {
    const problem = structuredClone(examples[0].problem);
    problem.objective[0] = 99;
    return problem;
  };
  const failureOf = (promise: Promise<unknown>) =>
    promise.then(
      () => null,
      (error: unknown) => (error instanceof SolveError ? { kind: error.kind, message: error.message } : error),
    );

  it("envía el problema y devuelve la respuesta del servidor", async () => {
    const fetchMock = reply(200, examples[1].response);
    vi.stubGlobal("fetch", fetchMock);
    const problem = unsaved();
    await expect(solveProblem(problem)).resolves.toEqual(examples[1].response);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe(`${serviceUrl("solver")}/api/solve`);
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual(problem);
  });

  it("los ejemplos se resuelven con su respuesta guardada, sin llamar al servidor", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    for (const example of examples) {
      const draft = problemToDraft(example.problem);
      expect(validateDraft(draft)).toEqual([]);
      await expect(solveProblem(draftToProblem(draft))).resolves.toBe(example.response);
    }
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("sin conexión, un problema propio muestra el error", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Failed to fetch")));
    expect(await failureOf(solveProblem(unsaved()))).toEqual({ kind: "unavailable", message: "" });
  });

  it("transmite el mensaje del servidor cuando rechaza el problema o falla", async () => {
    vi.stubGlobal("fetch", reply(422, { detail: "La restricción 1 tiene 1 coeficientes" }));
    expect(await failureOf(solveProblem(unsaved()))).toEqual({
      kind: "invalid",
      message: "La restricción 1 tiene 1 coeficientes",
    });
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("Internal Server Error", { status: 500 })));
    expect(await failureOf(solveProblem(unsaved()))).toEqual({ kind: "server", message: "" });
  });

  it("con demasiadas solicitudes (429) o el servidor ocupado (503) pide esperar con el mensaje del servidor", async () => {
    vi.stubGlobal("fetch", reply(429, { detail: "Demasiadas solicitudes. Intenta de nuevo en 12 segundos." }));
    expect(await failureOf(solveProblem(unsaved()))).toEqual({
      kind: "busy",
      message: "Demasiadas solicitudes. Intenta de nuevo en 12 segundos.",
    });
    vi.stubGlobal("fetch", reply(503, {}));
    expect(await failureOf(solveProblem(unsaved()))).toEqual({ kind: "busy", message: "" });
  });
});

describe("ejemplos guardados", () => {
  it("reproduce los resultados de los PDF", () => {
    const byId = Object.fromEntries(examples.map((example) => [example.id, example.response]));
    expect(byId.wyndor.solution?.z).toBe("36");
    expect(byId.radioterapia.solution?.z).toBe("21/4");
    expect(byId.multiples.multipleOptima).toBe(true);
    expect(byId.infactible.status).toBe("infeasible");
    expect(byId["no-acotado"].status).toBe("unbounded");
    expect(byId.degenerado.degenerate).toBe(true);
    expect(byId["tres-variables"].graphical.applicable).toBe(false);
  });
});
