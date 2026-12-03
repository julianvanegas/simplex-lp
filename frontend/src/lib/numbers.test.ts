import { describe, expect, it } from "vitest";
import { formatBigM, formatRational, formatSensitivity } from "./numbers";

describe("formato", () => {
  it("muestra M simbólica como en clase", () => {
    expect(formatBigM({ c: "2/5", m: "-11/10" }, "decimal")).toBe("−1,1M + 0,4");
    expect(formatBigM({ c: "0", m: "1" }, "fraction")).toBe("M");
    expect(formatRational("-1/3", "fraction")).toBe("−1/3");
  });

  it("usa la notación de Solver", () => {
    expect(formatSensitivity(null, "fraction")).toBe("∞");
    expect(formatSensitivity("9/2", "fraction")).toBe("9/2");
    expect(formatSensitivity("-1/2", "decimal")).toBe("−0,5");
  });
});
