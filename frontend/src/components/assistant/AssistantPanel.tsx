"use client";

import { useEffect, useLayoutEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import type { Problem } from "@/lib/contract";
import { useAssistantChat, type ChatMessage } from "@/hooks/useAssistantChat";
import { Variable } from "@/components/math/Math";
import { RobotIcon } from "@/components/ui/RobotIcon";

/** La caja de texto crece con el texto hasta este número de líneas; después aparece la barra. */
const MAX_INPUT_LINES = 4;

interface AssistantPanelProps {
  open: boolean;
  onClose: () => void;
  onProblemReady: (problem: Problem) => void;
}

/** Chat con el Asistente IA. Se mantiene montado al cerrarlo para no perder la conversación. */
export function AssistantPanel({ open, onClose, onProblemReady }: AssistantPanelProps) {
  const { messages, busy, answering, send: sendMessage, restart: restartChat } = useAssistantChat(onProblemReady);
  const [text, setText] = useState("");
  const [multiline, setMultiline] = useState(false);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (open) inputRef.current?.focus();
  }, [open]);

  // Ajusta el alto al texto, de 1 a MAX_INPUT_LINES líneas. Con más de una línea, el botón pasa debajo.
  useLayoutEffect(() => {
    const input = inputRef.current;
    if (!input) return;
    const lineHeight = parseFloat(getComputedStyle(input).lineHeight);
    input.style.height = "auto";
    const lines = Math.round(input.scrollHeight / lineHeight);
    input.style.height = `${Math.min(lines, MAX_INPUT_LINES) * lineHeight}px`;
    setMultiline(lines > 1);
  }, [text, open]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: "end" });
  }, [messages, busy]);

  const send = (event?: FormEvent) => {
    event?.preventDefault();
    const value = text.trim();
    if (!value || busy) return;
    setText("");
    sendMessage(value);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) send(event);
    if (event.key === "Escape") onClose();
  };

  const restart = () => {
    restartChat();
    setText("");
    inputRef.current?.focus();
  };

  return (
    <aside id="assistant-panel" className="assistant-panel" aria-label="Asistente IA" hidden={!open}>
      <header className="assistant-header">
        <h2 className="assistant-title">
          <RobotIcon size={20} />
          Asistente IA
        </h2>
        <div className="assistant-header-actions">
          <button type="button" className="assistant-text-button" onClick={restart} disabled={busy}>
            Nuevo problema
          </button>
          <button type="button" className="icon-button" onClick={onClose} aria-label="Cerrar Asistente IA" title="Cerrar Asistente IA">
            <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
              <path d="M3.5 3.5l9 9m0-9l-9 9" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
            </svg>
          </button>
        </div>
      </header>

      <div className="assistant-messages" role="log" aria-live="polite">
        {messages.map((message, index) => (
          <ChatBubble key={index} message={message} onReload={onProblemReady} onShowForm={onClose} />
        ))}
        {busy && <p className="message message-assistant message-busy">Pensando…</p>}
        <div ref={endRef} />
      </div>

      <form className="assistant-composer" onSubmit={send}>
        <div className={multiline ? "assistant-input assistant-input-multiline" : "assistant-input"}>
          <textarea
            ref={inputRef}
            value={text}
            rows={1}
            maxLength={4000}
            placeholder={answering ? "Escribe tu respuesta" : "Escribe tu problema"}
            aria-label={answering ? "Tu respuesta" : "Tu problema"}
            onChange={(event) => setText(event.target.value)}
            onKeyDown={onKeyDown}
          />
          <button
            type="submit"
            className="assistant-send"
            aria-label="Enviar a Asistente IA"
            title="Enviar a Asistente IA"
            disabled={busy || !text.trim()}
          >
            {/* Avión de papel: el cuerpo y el pliegue central. */}
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1.8"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M21.5 2.5 2.8 9.4l7.4 3.1 3.1 7.4z" />
              <path d="M21.5 2.5 10.2 12.5" />
            </svg>
          </button>
        </div>
        <p className="assistant-disclaimer">El asistente es una IA y puede cometer errores.</p>
      </form>
    </aside>
  );
}

/** Un mensaje del chat; el final trae qué representa cada variable y los botones para volver al problema. */
function ChatBubble({
  message,
  onReload,
  onShowForm,
}: {
  message: ChatMessage;
  onReload: (problem: Problem) => void;
  onShowForm: () => void;
}) {
  const { problem } = message;
  return (
    <div className={message.role === "user" ? "message message-user" : "message message-assistant"}>
      <p>{message.text}</p>
      {message.meanings && message.meanings.length > 0 && (
        <>
          <p className="message-legend-title">Cada variable representa:</p>
          <ul className="message-legend">
            {message.meanings.map((meaning, j) => (
              <li key={j}>
                <Variable name={`x${j + 1}`} />: {meaning}
              </li>
            ))}
          </ul>
        </>
      )}
      {problem && (
        <div className="message-actions">
          <button type="button" className="button-quiet" onClick={() => onReload(problem)}>
            Volver a cargar problema
          </button>
          <button type="button" className="button-quiet assistant-show-form" onClick={onShowForm}>
            Ver el formulario
          </button>
        </div>
      )}
    </div>
  );
}
