/** Direcciones del Solver y del Asistente IA. El servidor las lee de SOLVER_URL y ASSISTANT_URL al ejecutar. */
export interface ServiceUrls {
  solver: string;
  assistant: string;
}

let current: ServiceUrls | null = null;

const withoutTrailingSlash = (url: string) => url.trim().replace(/\/+$/, "");

/** Fija las direcciones que entregó el servidor. */
export function setServiceUrls(urls: ServiceUrls): void {
  current = { solver: withoutTrailingSlash(urls.solver), assistant: withoutTrailingSlash(urls.assistant) };
}

/** Dirección de un servicio. Falla si el servidor todavía no entregó las direcciones. */
export function serviceUrl(service: keyof ServiceUrls): string {
  if (!current) throw new Error("Las direcciones de los servicios no están configuradas.");
  return current[service];
}

/** Lee una variable de entorno del servidor; falla si no está definida. */
export function requiredEnv(name: string, value: string | undefined): string {
  const trimmed = value?.trim();
  if (!trimmed) throw new Error(`Falta la variable de entorno ${name}.`);
  return trimmed;
}
