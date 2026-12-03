"use client";

import { setServiceUrls, type ServiceUrls } from "@/lib/serviceUrls";

/** Entrega a los clientes del navegador las direcciones de los servicios que leyó el servidor. */
export function ServiceConfig({ urls }: { urls: ServiceUrls }) {
  setServiceUrls(urls);
  return null;
}
