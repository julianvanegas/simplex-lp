import { examples } from "@/lib/solverClient";
import { MAX_DIMENSION } from "@/lib/validation";
import { InfoTip } from "@/components/ui/InfoTip";
import { MoreMenu } from "@/components/ui/MoreMenu";

/** Controles de arriba del planteamiento: ejemplo, número de variables, menú JSON y botón de contraer. */
export function ModelControls({
  exampleId,
  nText,
  nInvalid,
  collapsed,
  onExampleChange,
  onNChange,
  onImport,
  onExport,
  onToggleCollapsed,
}: {
  exampleId: string;
  nText: string;
  nInvalid: boolean;
  collapsed: boolean;
  onExampleChange: (id: string) => void;
  onNChange: (nText: string) => void;
  onImport: () => void;
  onExport: () => void;
  /** Solo existe cuando hay una solución en pantalla; sin ella no se muestra el botón de contraer. */
  onToggleCollapsed?: () => void;
}) {
  const selectedExample = examples.find((example) => example.id === exampleId);
  return (
    <div className="model-controls">
      <div className="example-picker field">
        <label htmlFor="example-select">Problema</label>
        <div className="example-row">
          <select id="example-select" value={exampleId} onChange={(event) => onExampleChange(event.target.value)}>
            <option value="">Problema propio</option>
            {examples.map((example) => (
              <option key={example.id} value={example.id}>
                {example.title}
              </option>
            ))}
          </select>
          <InfoTip
            id="dimension-help"
            label="Información del problema"
            text={
              selectedExample
                ? selectedExample.description
                : `Hasta ${MAX_DIMENSION} variables y ${MAX_DIMENSION} restricciones. Decimales con coma o punto.`
            }
          />
        </div>
      </div>
      <label className="field">
        <span>Variables</span>
        <input
          id="field-n"
          className="cell"
          value={nText}
          size={3}
          autoComplete="off"
          aria-invalid={nInvalid || undefined}
          aria-describedby="dimension-help"
          onChange={(event) => onNChange(event.target.value)}
        />
      </label>
      <div className="model-corner">
        <MoreMenu
          items={[
            { label: "Importar JSON", onSelect: onImport },
            { label: "Exportar JSON", onSelect: onExport },
          ]}
        />
        {onToggleCollapsed && <CollapseButton collapsed={collapsed} onClick={onToggleCollapsed} />}
      </div>
    </div>
  );
}

function CollapseButton({ collapsed, onClick }: { collapsed: boolean; onClick: () => void }) {
  const label = collapsed ? "Expandir planteamiento" : "Contraer planteamiento";
  return (
    <button
      type="button"
      className="icon-button collapse-toggle"
      aria-label={label}
      title={label}
      aria-expanded={!collapsed}
      aria-controls="problem-body"
      onClick={onClick}
    >
      <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
        <path
          d={collapsed ? "M3.5 6l4.5 4.5L12.5 6" : "M3.5 10L8 5.5l4.5 4.5"}
          fill="none"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </button>
  );
}
