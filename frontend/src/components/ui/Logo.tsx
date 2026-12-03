/** Logo de SimpleX LP. Se usa en el encabezado de la página y en el del informe PDF. */
export function Logo() {
  return (
    <h1 className="logo" aria-label="SimpleX LP">
      <span aria-hidden="true">
        Simple<span className="logo-x">X</span>
        <span className="logo-box"><span>LP</span></span>
      </span>
    </h1>
  );
}
