import { Sym } from "@/components/math/Math";

/** Símbolos del simplex revisado, en letra de fórmula. */
export const J = <var>j</var>;
export const B_INV = <Sym sup="−1">B</Sym>;
export const C_B = <Sym sub="B">c</Sym>;
export const X_B = <Sym sub="B">x</Sym>;
export const REDUCED_COST = <><Sym sub={J}>z</Sym> − <Sym sub={J}>c</Sym></>;
