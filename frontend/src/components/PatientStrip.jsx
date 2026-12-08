import "../styles/patient-strip.css";

function getInitials(name) {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("");
}

function PatientStrip({ name, items, children }) {
  return (
    <div className="patient-strip">
      <span className="patient-strip__avatar label-mono" aria-hidden>
        {getInitials(name)}
      </span>

      <dl className="patient-strip__list">
        {items.map((item) => (
          <div key={item.label} className="patient-strip__item">
            <dt className="patient-strip__label label-mono">{item.label}</dt>
            <dd className="body-md">{item.value}</dd>
          </div>
        ))}
      </dl>

      {children && <div className="patient-strip__aside">{children}</div>}
    </div>
  );
}

export default PatientStrip;
