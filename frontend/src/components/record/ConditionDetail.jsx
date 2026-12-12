import { Info } from "lucide-react";
import Meter from "../Meter.jsx";
import { formatScore } from "../../utils/format.js";
import "../../styles/record/condition-detail.css";

function ConditionDetail({ item, isExample = false }) {
  const { calibrated_score, raw_score, threshold, result, flag_reason } = item;

  if (calibrated_score == null) {
    return (
      <p className="condition-detail__reason-text body-rg">{flag_reason}</p>
    );
  }

  const isAbove = calibrated_score >= threshold;
  const points = (Math.abs(calibrated_score - threshold) * 100).toFixed(2);
  const reason =
    result === "uncertain"
      ? flag_reason
      : `Calibrated risk ${formatScore(calibrated_score)} is ${
          isAbove ? "at or above" : "below"
        } the referral threshold ${formatScore(threshold)}.`;

  return (
    <div className="condition-detail">
      <div className="condition-detail__stats">
        <div className="condition-detail__stat">
          <p className="label-mono condition-detail__label">Calibrated risk</p>
          <p
            className={`condition-detail__value condition-detail__value--${result}`}
          >
            {formatScore(calibrated_score)}
          </p>
          <Meter
            value={calibrated_score}
            result={result}
            label="Calibrated risk"
          />
        </div>

        <div className="condition-detail__stat">
          <p className="label-mono condition-detail__label">Raw score</p>
          <p className="condition-detail__value">{raw_score.toFixed(2)}</p>
          <p className="condition-detail__row condition-detail__row--split">
            <span className="label-mono condition-detail__label">
              Threshold
            </span>
            <span className="mono-meta">
              {formatScore(threshold)}
              {isExample && " (example)"}
            </span>
          </p>
        </div>
      </div>

      <div className="condition-detail__section">
        <p className="condition-detail__row">
          <span className="label-mono condition-detail__label">Difference</span>
          <span className={`mono-meta condition-detail__points--${result}`}>
            {points} points {isAbove ? "above" : "below"} threshold
          </span>
        </p>
        <Meter
          value={calibrated_score}
          marker={threshold}
          result={result}
          label="Calibrated risk against threshold"
        />
      </div>

      <div className="condition-detail__section">
        <p
          className={`label-mono condition-detail__reason condition-detail__reason--${result}`}
        >
          <Info size={14} aria-hidden />
          <span>
            {result === "no_concern"
              ? "Why it was not flagged"
              : "Why it was flagged"}
          </span>
        </p>
        <p className="condition-detail__reason-text body-rg">{reason}</p>
      </div>
    </div>
  );
}

export default ConditionDetail;
