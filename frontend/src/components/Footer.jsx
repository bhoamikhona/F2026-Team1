import { Link } from "react-router-dom";
import logoDark from "../assets/images/logo-dark.png";
import logoLight from "../assets/images/logo-light.png";
import "../styles/footer.css";

const DISCLAIMER =
  "Triage, not diagnosis. Refer and Uncertain results need a full eye examination by an eye care professional.";

const TEAM_URL = "https://github.com/htmw/F2026-EyeQ/wiki";

const TEAM = [
  { name: "Bhoami K Khona", url: "https://github.com/bhoamikhona" },
  { name: "Negar Kamvij", url: "https://github.com/Negarkamvij" },
  { name: "Anel Bazarbayeva", url: "https://github.com/anelbazarbayeva95" },
  { name: "Shridhi Patel", url: "https://github.com/shridhi15" },
  { name: "Krushi Patel", url: "https://github.com/patelkrushi83" },
  { name: "Ansh Kevadiya", url: "https://github.com/Anshu0218" },
  { name: "Smit Meghapara", url: "https://github.com/smitmeghapara" },
];

const LINKS = [
  { label: "About", to: "/about" },
  { label: "Upload", to: "/upload" },
  { label: "Patients", to: "/patients" },
  { label: "History", to: "/history" },
];

function Footer() {
  return (
    <footer className="footer">
      <div className="footer__inner">
        <div className="footer__top">
          <div className="footer__brand">
            <div className="footer__logo">
              <img
                src={logoLight}
                alt=""
                className="footer__logo-img footer__logo-img--dark"
              />
              <img
                src={logoDark}
                alt=""
                className="footer__logo-img footer__logo-img--light"
              />
              <div>
                <p className="footer__wordmark logo-wordmark">DUAL</p>
                <p className="footer__muted logo-descriptor">
                  OCULAR DISEASE SCREENER
                </p>
              </div>
            </div>

            <p className="footer__muted body-rg">{DISCLAIMER}</p>
          </div>

          <div className="footer__team">
            <a
              href={TEAM_URL}
              target="_blank"
              rel="noreferrer"
              className="footer__team-link body-semibold"
            >
              Team EyeQ
            </a>
            <ul className="footer__names">
              {TEAM.map((member) => (
                <li key={member.name}>
                  <a
                    href={member.url}
                    target="_blank"
                    rel="noreferrer"
                    className="footer__link body-rg"
                  >
                    {member.name}
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="footer__bottom">
          <p className="footer__muted caption-rg">
            © 2026 Team EyeQ · CS 691 Capstone
          </p>

          <nav className="footer__links" aria-label="Footer">
            {LINKS.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className="footer__link caption-rg"
              >
                {link.label}
              </Link>
            ))}
          </nav>
        </div>
      </div>
    </footer>
  );
}

export default Footer;
