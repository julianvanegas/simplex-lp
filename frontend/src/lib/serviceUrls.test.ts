import { describe, expect, it } from "vitest";
import { requiredEnv, serviceUrl, setServiceUrls } from "./serviceUrls";

describe("direcciones de los servicios", () => {
  it("falla si el servidor no entregó las direcciones", () => {
    expect(() => serviceUrl("solver")).toThrow("no están configuradas");
  });

  it("toma las direcciones del servidor sin la barra final", () => {
    setServiceUrls({ solver: "https://solver.example.com/", assistant: " https://assistant.example.com// " });
    expect(serviceUrl("solver")).toBe("https://solver.example.com");
    expect(serviceUrl("assistant")).toBe("https://assistant.example.com");
  });

  it("exige que cada variable esté definida y no vacía", () => {
    expect(requiredEnv("SOLVER_URL", " http://localhost:8000 ")).toBe("http://localhost:8000");
    expect(() => requiredEnv("SOLVER_URL", undefined)).toThrow("Falta la variable de entorno SOLVER_URL.");
    expect(() => requiredEnv("ASSISTANT_URL", "  ")).toThrow("Falta la variable de entorno ASSISTANT_URL.");
  });
});
