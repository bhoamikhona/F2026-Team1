import Meter from "../Meter.jsx";
import ResultChip from "../ResultChip.jsx";
import { formatScore } from "../../utils/format.js";
import "../../styles/patient/triage-tile.css";

function TriageTile({ label, score, threshold, result }) {
  const hasScore = score !== null && score !== undefined;

  return (
    <div className="triage-tile">
      <p className="triage-tile__label label-mono">{label}</p>

      <div className="triage-tile__row">
        <p className="mono-score">{hasScore ? formatScore(score) : "—"}</p>
        {result && <ResultChip result={result} />}
      </div>

      {hasScore && result && (
        <Meter value={score} marker={threshold} result={result} label={label} />
      )}
    </div>
  );
}

export default TriageTile;
