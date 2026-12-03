import type { Metadata } from "next";
import { Hanken_Grotesk, STIX_Two_Text } from "next/font/google";
import { connection } from "next/server";
import { Suspense } from "react";
import { ServiceConfig } from "@/components/ServiceConfig";
import { requiredEnv } from "@/lib/serviceUrls";
import "./globals.css";

const interfaceFont = Hanken_Grotesk({
  variable: "--font-interface",
  subsets: ["latin"],
});

const mathFont = STIX_Two_Text({
  variable: "--font-math",
  subsets: ["latin"],
  style: ["normal", "italic"],
});

export const metadata: Metadata = {
  title: "SimpleX LP",
  description: "Programación lineal con el método Simplex de la Gran M y el método gráfico.",
};

/** Lee las direcciones de los servicios en cada petición, para que la misma imagen sirva en cualquier entorno. */
async function RuntimeServiceConfig() {
  await connection();
  return (
    <ServiceConfig
      urls={{
        solver: requiredEnv("SOLVER_URL", process.env.SOLVER_URL),
        assistant: requiredEnv("ASSISTANT_URL", process.env.ASSISTANT_URL),
      }}
    />
  );
}

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="es" className={`${interfaceFont.variable} ${mathFont.variable}`}>
      <body>
        <Suspense>
          <RuntimeServiceConfig />
        </Suspense>
        {children}
      </body>
    </html>
  );
}
