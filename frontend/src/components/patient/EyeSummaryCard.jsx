import { ScanEye, Plus } from "lucide-react";
import Button from "../Button.jsx";
import Card from "../Card.jsx";
import ResultChip from "../ResultChip.jsx";
import TextLink from "../TextLink.jsx";
import AttentionPanel from "./AttentionPanel.jsx";
import TriageTile from "./TriageTile.jsx";
import { CONDITION_LABELS } from "../../data/labels.js";
import { assetUrl } from "../../services/api.js";
import { formatDate } from "../../utils/format.js";
import "../../styles/patient/eye-summary-card.css";

const EYES = {
  right: { badge: "OD", title: "Right eye (OD)", name: "right eye" },
  left: { badge: "OS", title: "Left eye (OS)", name: "left eye" },
};

function getAttention(screening) {
  const focus =
    screening.conditions.find((item) => item.result === "refer") ??
    screening.conditions.find((item) => item.result === "uncertain");

  if (focus) {
    const condition = CONDITION_LABELS[focus.condition];

    if (focus.heatmap_url) {
      return {
        imageUrl: assetUrl(focus.heatmap_url),
        eyebrow: "Heatmap (Grad-CAM)",
        title: `${condition} heatmap`,
        description: `Shows what influenced the ${condition.toLowerCase()} score, not where disease is.`,
      };
    }

    if (screening.image?.url) {
      return {
        imageUrl: assetUrl(screening.image.url),
        eyebrow: "Processed photo",
        title: `${condition} heatmap unavailable`,
        description:
          "No Grad-CAM heatmap is available for this result. The processed fundus photo is shown instead.",
      };
    }

    return {
      imageUrl: null,
      eyebrow: "No image",
      title: `${condition} heatmap and photo unavailable`,
      description:
        "Neither the Grad-CAM heatmap nor the processed fundus photo is available for this result.",
    };
  }

  return {
    imageUrl: assetUrl(screening.image?.url),
    eyebrow: "Original photo",
    title: "No referral findings",
    description:
      "Cataract and glaucoma are both below their referral thresholds.",
  };
}

function EyeSummaryCard({ eye, screening, patientId }) {
  const { badge, title, name } = EYES[eye];

  return (
    <Card>
      <header className="eye-summary__header">
        <span className="eye-summary__badge mono-meta">{badge}</span>

        <div className="eye-summary__title">
          <h3 className="h3">{title}</h3>
          <p className="eye-summary__subtitle caption-rg">
            {screening
              ? `Latest screening ${formatDate(screening.created_at)} • ${screening.id}`
              : "No screening yet"}
          </p>
        </div>

        {screening?.overall_result && (
          <ResultChip result={screening.overall_result} />
        )}
      </header>

      {screening ? (
        <>
          <div className="eye-summary__tiles">
            {screening.conditions.map((item) => (
              <TriageTile
                key={item.condition}
                label={CONDITION_LABELS[item.condition]}
                score={item.calibrated_score}
                threshold={item.threshold}
                result={item.result}
              />
            ))}
          </div>

          <AttentionPanel {...getAttention(screening)} />

          <footer className="eye-summary__footer">
            <TextLink to={`/results/${screening.id}`} strong>
              View result
            </TextLink>
            <span className="eye-summary__divider" aria-hidden="true" />
            <TextLink to={`/results/${screening.id}/record`} strong>
              View full record
            </TextLink>
          </footer>
        </>
      ) : (
        <div className="eye-summary__empty">
          <ScanEye size={32} aria-hidden />
          <p className="body-rg">
            This eye has not been screened for this patient.
          </p>
          <Button
            variant="secondary"
            icon={Plus}
            to={`/upload?patient=${patientId}`}
          >
            Screen {name}
          </Button>
        </div>
      )}
    </Card>
  );
}

export default EyeSummaryCard;
