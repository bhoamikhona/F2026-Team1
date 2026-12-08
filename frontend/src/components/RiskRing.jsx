import "../styles/risk-ring.css";

const TONES = {
  no_concern: "success",
  refer: "danger",
  uncertain: "warning",
};

function getPoint(fraction, radius) {
  const angle = fraction * 2 * Math.PI;
  return { x: 18 + radius * Math.cos(angle), y: 18 + radius * Math.sin(angle) };
}

function RiskRing({ value, result, marker, label = "Calibrated risk" }) {
  const percent = Math.round(Math.min(Math.max(value, 0), 1) * 100);
  const fraction = marker == null ? null : Math.min(Math.max(marker, 0), 1);
  const inner = fraction == null ? null : getPoint(fraction, 14.8);
  const outer = fraction == null ? null : getPoint(fraction, 18);

  return (
    <div
      className={`risk-ring risk-ring--${TONES[result]}`}
      role="img"
      aria-label={`${label} ${percent} percent`}
    >
      <svg className="risk-ring__svg" viewBox="0 0 36 36" aria-hidden="true">
        <circle className="risk-ring__track" cx="18" cy="18" r="16.4" />
        {percent > 0 && (
          <circle
            className="risk-ring__arc"
            cx="18"
            cy="18"
            r="16.4"
            pathLength="100"
            strokeDasharray={`${percent} 100`}
          />
        )}
        {fraction != null && (
          <g className="risk-ring__marker">
            <line
              className="risk-ring__marker-halo"
              x1={inner.x}
              y1={inner.y}
              x2={outer.x}
              y2={outer.y}
            />
            <line
              className="risk-ring__marker-line"
              x1={inner.x}
              y1={inner.y}
              x2={outer.x}
              y2={outer.y}
            />
          </g>
        )}
      </svg>
      <span className="risk-ring__value label-mono" aria-hidden="true">
        {percent}%
      </span>
    </div>
  );
}

export default RiskRing;
