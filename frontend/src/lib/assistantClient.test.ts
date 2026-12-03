import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { AssistantError, formulate } from "./assistantClient";
import { setServiceUrls } from "./serviceUrls";

const reply = (status: number, body: unknown) =>
  vi.fn().mockImplementation(async () => new Response(JSON.stringify(body), { status }));

const messageOf = (promise: Promise<unknown>) =>
  promise.then(
    () => null,
    (error: unknown) => (error instanceof AssistantError ? error.message : error),
  );

describe("errores del Asistente IA", () => {
  beforeAll(() => setServiceUrls({ solver: "http://solver.test", assistant: "http://assistant.test" }));

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("en 429 y 503 muestra el mensaje del servidor, que dice el motivo y cuánto esperar", async () => {
    vi.stubGlobal("fetch", reply(429, { detail: "Demasiadas solicitudes. Intenta de nuevo en 30 segundos." }));
    expect(await messageOf(formulate("un problema cualquiera"))).toBe("Demasiadas solicitudes. Intenta de nuevo en 30 segundos.");
    vi.stubGlobal("fetch", reply(429, { detail: "Se agotó la cuota del modelo. Intenta de nuevo más tarde." }));
    expect(await messageOf(formulate("un problema cualquiera"))).toBe("Se agotó la cuota del modelo. Intenta de nuevo más tarde.");
    vi.stubGlobal("fetch", reply(503, { detail: "El servidor está ocupado. Intenta de nuevo en unos segundos." }));
    expect(await messageOf(formulate("un problema cualquiera"))).toBe("El servidor está ocupado. Intenta de nuevo en unos segundos.");
  });

  it("sin mensaje del servidor usa el propio", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response("Bad Gateway", { status: 503 })));
    expect(await messageOf(formulate("un problema cualquiera"))).toMatch(/no está disponible/);
    vi.stubGlobal("fetch", reply(429, {}));
    expect(await messageOf(formulate("un problema cualquiera"))).toMatch(/demasiadas solicitudes/);
  });

  it("en 422 conserva el mensaje propio, más claro que el detalle técnico de la plantilla", async () => {
    vi.stubGlobal("fetch", reply(422, { detail: "El modelo devolvió una plantilla mal formada: 'variables'" }));
    expect(await messageOf(formulate("un problema cualquiera"))).toMatch(/^No pude formular ese problema/);
  });
});
