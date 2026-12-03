import { describe, expect, it } from "vitest";
import { examples } from "./solverClient";
import { addConstraint, emptyDraft, parseNumber, problemToDraft, removeConstraint, resizeDraft, validateDraft } from "./validation";

describe("validación", () => {
  it("acepta coma, punto y signo", () => {
    expect(parseNumber("0,3")).toBe(0.3);
    expect(parseNumber("-2.5")).toBe(-2.5);
    expect(parseNumber("abc")).toBeNull();
    expect(parseNumber("1e5")).toBeNull();
  });

  it("reporta campos vacíos y valores no numéricos", () => {
    const draft = emptyDraft(1, 1);
    draft.objective[0] = "x";
    const fields = validateDraft(draft).map((issue) => issue.field);
    expect(fields).toEqual(["c-0", "a-0-0", "b-0"]);
  });

  it("reporta dimensiones fuera de rango e inconsistentes", () => {
    const draft = emptyDraft(2, 1);
    expect(validateDraft({ ...draft, nText: "21" })[0].field).toBe("n");
    const messages = validateDraft({ ...draft, nText: "3" }).map((issue) => issue.message);
    expect(messages.some((message) => message.includes("se indicaron 3 variables"))).toBe(true);
  });

  it("agrega y quita restricciones sin perder las demás", () => {
    const draft = problemToDraft(examples[0].problem);
    const added = addConstraint(draft);
    expect(added.constraints).toHaveLength(draft.constraints.length + 1);
    expect(added.constraints.at(-1)).toEqual({ coefficients: ["", ""], relation: "<=", rhs: "" });
    const removed = removeConstraint(added, 0);
    expect(removed.constraints).toEqual(added.constraints.slice(1));
    expect(removeConstraint(emptyDraft(2, 1), 0).constraints).toHaveLength(1);
  });

  it("conserva los valores al cambiar dimensiones", () => {
    const draft = problemToDraft(examples[0].problem);
    const resized = resizeDraft(draft, 3, 4);
    expect(resized.objective).toEqual(["3", "5", ""]);
    expect(resized.constraints).toHaveLength(4);
  });
});
