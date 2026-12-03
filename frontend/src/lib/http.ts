/** Mensaje `detail` de una respuesta de error del Solver o del Asistente IA ("" si no lo hay). */
export async function readDetail(response: Response): Promise<string> {
  try {
    const body = await response.json();
    return typeof body?.detail === "string" ? body.detail : "";
  } catch {
    return "";
  }
}

/** Respuestas en las que el servidor pide esperar: límite de solicitudes (429) u ocupado (503). */
export function isBusy(status: number): boolean {
  return status === 429 || status === 503;
}
