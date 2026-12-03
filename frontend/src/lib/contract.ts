/**
 * Contrato de la API de cálculo (`POST /api/solve`), tal como lo publica su `/openapi.json`.
 * La API es la dueña del contrato: si cambia, estos tipos se actualizan para seguirla.
 * Los valores viajan como racionales exactos en texto ("2/5", "-3", "0").
 */
export type Rational = string;

/** Valor de la forma c + m·M, con M simbólica. */
export interface BigMValue {
  c: Rational;
  m: Rational;
}

export type Sense = "max" | "min";
export type Relation = "<=" | ">=" | "=";

export interface Constraint {
  coefficients: number[];
  relation: Relation;
  rhs: number;
}

export interface Problem {
  sense: Sense;
  objective: number[];
  constraints: Constraint[];
}

export type VariableKind = "decision" | "slack" | "excess" | "artificial";

export interface StandardForm {
  minToMax: boolean;
  objectiveTarget: "Z" | "-Z";
  variables: { name: string; kind: VariableKind; constraint: number | null }[];
  objective: { var: string; coef: BigMValue }[];
  constraints: {
    index: number;
    flipped: boolean;
    originalRelation: Relation;
    normalizedRelation: Relation;
    terms: { var: string; coef: Rational }[];
    rhs: Rational;
  }[];
  initialBasis: string[];
  row0BeforePricing: { coefficients: BigMValue[]; rhs: BigMValue };
  pricedOutRows: number[];
}

export interface TableauRow {
  equation: number;
  basic: string;
  coefficients: Rational[];
  rhs: Rational;
  ratio: Rational | null;
}

export interface Tableau {
  objectiveRow: { zCoefficient: 1 | -1; coefficients: BigMValue[]; rhs: BigMValue };
  rows: TableauRow[];
}

export interface PivotDecision {
  type: "pivot" | "alternate-pivot";
  rule: "dantzig" | "bland";
  entering: string;
  enteringColumn: number;
  enteringCost: BigMValue;
  leaving: string;
  pivotRow: number;
  pivotValue: Rational;
  minRatio: Rational;
  enteringTie: string[];
  leavingTie: string[];
  firstOptimal?: boolean;
}

/** Qué se decidió en una iteración: pivotear, terminar en un óptimo, o detenerse por infactible o no acotado. */
export type Decision =
  | PivotDecision
  | { type: "optimal"; alternateEntering?: string }
  | { type: "alternate-optimal"; alternateEntering?: string }
  | { type: "infeasible"; artificials: string[] }
  | {
      type: "unbounded";
      entering: string;
      enteringColumn: number;
      enteringCost: BigMValue;
      enteringTie: string[];
    };

/**
 * Operación de fila. `scale`: (target) ← factor × (source). `eliminate`: (target) ← (target) + factor × (source).
 * La fila 0 es el renglón 0.
 */
export type RowOperation =
  | { kind: "scale"; target: number; source: number; factor: Rational }
  | { kind: "eliminate"; target: number; source: number; factor: BigMValue };

export interface Iteration {
  index: number;
  phase: "main" | "alternate";
  tableau: Tableau;
  operations: RowOperation[] | null;
  basis: string[];
  decision: Decision;
}

export interface Solution {
  variables: { name: string; value: Rational }[];
  z: Rational;
  constraints: {
    index: number;
    lhs: Rational;
    relation: Relation;
    rhs: Rational;
    kind: "slack" | "excess" | "equality";
    amount: Rational;
  }[];
}

/** En los rangos, null significa sin límite (el 1E+30 de Solver de Excel); la interfaz lo muestra como ∞. */
export interface Sensitivity {
  variables: {
    name: string;
    finalValue: Rational;
    reducedCost: Rational;
    objectiveCoefficient: Rational;
    allowableIncrease: Rational | null;
    allowableDecrease: Rational | null;
  }[];
  constraints: {
    name: string;
    finalValue: Rational;
    shadowPrice: Rational;
    rhs: Rational;
    allowableIncrease: Rational | null;
    allowableDecrease: Rational | null;
  }[];
}

export interface GraphVertex {
  label: string;
  x1: Rational;
  x2: Rational;
  z: Rational;
  optimal: boolean;
  lines: string[];
}

export interface GraphPoint {
  x1: Rational;
  x2: Rational;
}

export interface GraphViewBounds {
  xMax: Rational;
  yMax: Rational;
}

export type Graphical =
  | { applicable: false }
  | {
      applicable: true;
      regionEmpty: boolean;
      regionBounded: boolean;
      vertices: GraphVertex[];
      infeasibleCorners: { x1: Rational; x2: Rational; z: Rational; lines: string[] }[];
      objectiveLine: { a: Rational; b: Rational; z: Rational } | null;
      status?: "optimal" | "infeasible" | "unbounded";
      multipleOptima?: boolean;
      viewBounds?: GraphViewBounds | null;
      /** Vértices de la región factible en orden; vacío si no hay región. */
      regionPolygon: GraphPoint[];
      cutPoints: GraphPoint[];
    };

/** Método gráfico cuando el problema tiene 2 variables. */
export type ApplicableGraphical = Extract<Graphical, { applicable: true }>;

/** Iteración del simplex revisado: se calcula a partir de B⁻¹, sin el tablero completo. */
export interface RevisedIteration {
  index: number;
  phase: "main" | "alternate";
  /** Variables básicas, en el orden de las filas de B. */
  basis: string[];
  /** c_B: costos de las básicas en la función que se maximiza (Z o −Z). */
  basicCosts: BigMValue[];
  inverse: Rational[][];
  /** x_B = B⁻¹ b. */
  values: Rational[];
  /** c_B · x_B, el valor de la función que se maximiza. */
  objective: BigMValue;
  /** z_j − c_j de las variables no básicas. */
  reducedCosts: { var: string; cost: BigMValue }[];
  /** d = B⁻¹ a_j de la variable que entra; null si no entra ninguna. */
  enteringColumn: Rational[] | null;
  ratios: (Rational | null)[] | null;
  decision: Decision;
}

/** Lo que es igual en los dos métodos: resultado, solución e indicadores del recorrido. */
interface MethodResult<I> {
  status: "optimal" | "infeasible" | "unbounded";
  solution: Solution | null;
  degenerateIterations: number[];
  cycleDetectedAt: number | null;
  iterations: I[];
}

export type BigMResult = MethodResult<Iteration>;
export type RevisedResult = MethodResult<RevisedIteration>;

/** Comparación de los dos métodos; solo existe cuando los dos resolvieron el problema. */
export interface MethodComparison {
  sameStatus: boolean;
  sameSolution: boolean;
  /** true si los dos métodos visitan las mismas bases en el mismo orden. */
  sameBases: boolean;
}

/**
 * El resultado (estado, solución, sensibilidad) es el de la Gran M o, si falla, el del simplex revisado.
 * Un método que falla llega en null, y con él la comparación.
 */
export interface SolveResponse {
  status: "optimal" | "infeasible" | "unbounded";
  multipleOptima: boolean;
  degenerate: boolean;
  standardForm: StandardForm;
  solution: Solution | null;
  alternateSolution: Solution | null;
  optimalRay: Rational[] | null;
  sensitivity: Sensitivity | null;
  graphical: Graphical;
  bigM: BigMResult | null;
  revised: RevisedResult | null;
  comparison: MethodComparison | null;
}
