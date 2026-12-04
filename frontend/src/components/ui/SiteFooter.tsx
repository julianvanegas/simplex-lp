import { GitHubIcon } from "@/components/ui/GitHubIcon";

const REPOSITORY_URL = "https://github.com/julianvanegas/simplex-lp";
const USER_MANUAL_URL = "https://drive.google.com/file/d/1x4unRUkPDleHr3uvCAoJcPA7lS7q0qBE/view";

/** Pie de la página: enlaces al código fuente y al manual de usuario, que se abren en otra pestaña. */
export function SiteFooter() {
  return (
    <footer className="site-footer">
      <nav aria-label="Enlaces del proyecto">
        <a href={REPOSITORY_URL} target="_blank" rel="noopener noreferrer">
          <GitHubIcon />
          GitHub
        </a>
        <a href={USER_MANUAL_URL} target="_blank" rel="noopener noreferrer">
          Manual de usuario
        </a>
      </nav>
    </footer>
  );
}
