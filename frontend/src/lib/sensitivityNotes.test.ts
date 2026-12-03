import { describe, expect, it } from "vitest";
import { constraintNote, criticalConstraints, variableNote } from "./sensitivityNotes";
import { examples } from "./solverClient";

const wyndor = examples.find((item) => item.id === "wyndor")!.response;
const sensitivity = wyndor.sensitivity!;

describe("notas de sensibilidad", () => {
  it("una variable básica cambia Z según su valor", () => {
    expect(variableNote(sensitivity.variables[0])).toEqual({ name: "x1", zChange: "2", increase: "9/2", decrease: "3" });
    expect(variableNote({ ...sensitivity.variables[0], finalValue: "0" }).zChange).toBeNull();
  });

  it("el precio sombra dice si Z sube, baja o no cambia", () => {
    expect(constraintNote(sensitivity.constraints[0]).effect).toEqual({ direction: "none" });
    expect(constraintNote(sensitivity.constraints[1]).effect).toEqual({ direction: "increases", amount: "3/2" });
    expect(constraintNote({ ...sensitivity.constraints[1], shadowPrice: "-3/2" }).effect).toEqual({
      direction: "decreases",
      amount: "3/2",
    });
    expect(constraintNote(sensitivity.constraints[0]).increase).toBeNull();
  });

  it("son críticas las restricciones activas con precio sombra distinto de cero", () => {
    expect(criticalConstraints(sensitivity, wyndor.solution)).toEqual([1, 2]);
  });
});
