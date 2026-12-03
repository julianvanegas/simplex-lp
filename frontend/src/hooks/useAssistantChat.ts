import { useState } from "react";
import type { Problem } from "@/lib/contract";
import {
  AssistantError,
  complete,
  formulate,
  toProblem,
  type AssistantAnswer,
  type AssistantOutcome,
  type AssistantQuestion,
  type AssistantTemplate,
} from "@/lib/assistantClient";

export interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  /** Solo en el mensaje final: el problema que se cargó, para volver a cargarlo o ir al formulario. */
  problem?: Problem;
  /** Solo en el mensaje final: qué representa cada x en el problema, en orden. */
  meanings?: string[];
}

/** Datos faltantes que el usuario está respondiendo, uno por mensaje. */
interface PendingQuestions {
  problem: string;
  template: AssistantTemplate;
  questions: AssistantQuestion[];
  answers: AssistantAnswer[];
  round: number;
}

const GREETING: ChatMessage = {
  role: "assistant",
  text: "¡Hola! Te ayudo a plantear tu problema de programación lineal. Escríbelo en lenguaje natural.",
};

/**
 * Conversación con el Asistente IA: el primer mensaje es el problema y los siguientes responden, uno por uno,
 * los datos que faltan. Cuando el problema está completo se entrega con `onProblemReady`.
 */
export function useAssistantChat(onProblemReady: (problem: Problem) => void) {
  const [messages, setMessages] = useState<ChatMessage[]>([GREETING]);
  const [pending, setPending] = useState<PendingQuestions | null>(null);
  const [busy, setBusy] = useState(false);

  const say = (message: ChatMessage) => setMessages((current) => [...current, message]);

  const handleOutcome = (outcome: AssistantOutcome, problem: string, round: number) => {
    if (outcome.status === "complete" && outcome.problem) {
      const ready = toProblem(outcome.problem);
      setPending(null);
      onProblemReady(ready);
      say({
        role: "assistant",
        text: "Listo, el problema está completo. Lo cargué en el formulario para que lo revises antes de resolver.",
        problem: ready,
        meanings: outcome.template.variables,
      });
    } else if (outcome.status === "needs_input" && outcome.questions.length > 0) {
      setPending({ problem, template: outcome.template, questions: outcome.questions, answers: [], round });
      say({ role: "assistant", text: outcome.questions[0].text });
    } else {
      setPending(null);
      say({
        role: "assistant",
        text: "No pude completar todos los datos. Revisa el enunciado y vuelve a escribirlo con los valores que faltan.",
      });
    }
  };

  const run = async (request: () => Promise<void>) => {
    setBusy(true);
    try {
      await request();
    } catch (error) {
      if (!(error instanceof AssistantError)) throw error;
      setPending(null);
      say({ role: "assistant", text: error.message });
    } finally {
      setBusy(false);
    }
  };

  const answer = (value: string, current: PendingQuestions) => {
    const question = current.questions[current.answers.length];
    const answers = [...current.answers, { id: question.id, value, question: question.text }];
    const next = current.questions[answers.length];
    if (next) {
      setPending({ ...current, answers });
      say({ role: "assistant", text: next.text });
      return;
    }
    // Ya respondió todas: se envían juntas en un solo turno.
    void run(async () => {
      const outcome = await complete(current.template, answers, current.round, current.problem);
      handleOutcome(outcome, current.problem, current.round + 1);
    });
  };

  /** Envía un mensaje del usuario: el problema, o la respuesta a la pregunta pendiente. */
  const send = (value: string) => {
    say({ role: "user", text: value });
    if (pending) answer(value, pending);
    else void run(async () => handleOutcome(await formulate(value), value, 1));
  };

  const restart = () => {
    setPending(null);
    setMessages([GREETING]);
  };

  return { messages, busy, answering: pending !== null, send, restart };
}
