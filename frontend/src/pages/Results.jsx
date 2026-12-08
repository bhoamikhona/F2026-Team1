import { useParams } from "react-router-dom";
import { FileText, UserRound } from "lucide-react";
import Button from "../components/Button.jsx";
import Breadcrumbs from "../components/Breadcrumbs.jsx";
import Card from "../components/Card.jsx";
import Loader from "../components/Loader.jsx";
import PatientStrip from "../components/PatientStrip.jsx";
import ResultChip from "../components/ResultChip.jsx";
import RiskRing from "../components/RiskRing.jsx";
import TextLink from "../components/TextLink.jsx";
import HeatmapPanel from "../components/results/HeatmapPanel.jsx";
import { useScreening } from "../hooks/useScreening.js";
import { assetUrl } from "../services/api.js";
import "../styles/results/results.css";
import { EYE_LABELS, CONDITION_LABELS, RESULT_LABELS } from "../data/labels.js";
import { formatDate } from "../utils/format.js";

function toPercent(value) {
  return `${Math.round(value * 100)}%`;
}

function ResultsMessage({ children }) {
  return (
    <main className="main results">
      <div className="results__back">
        <TextLink to="/history">Back to History</TextLink>
      </div>
      <p className="body-md">{children}</p>
    </main>
  );
}

function Results() {
  const { id } = useParams();
  const { screening, error, isLoading } = useScreening(id);

  if (isLoading) {
    return (
      <main className="main results">
        <Loader label="Loading screening" />
      </main>
    );
  }

  if (error?.status === 404) {
    return <ResultsMessage>Screening {id} was not found.</ResultsMessage>;
  }

  if (error) {
    return (
      <ResultsMessage>
        Could not load screening {id}. {error.message}
      </ResultsMessage>
    );
  }

  if (screening.skipped) {
    return (
      <ResultsMessage>
        This eye was skipped, so there is no result to show.
      </ResultsMessage>
    );
  }

  const { patient, eye, image } = screening;
  const conditions = screening.conditions.map((item) => ({
    ...item,
    heatmap_url: assetUrl(item.heatmap_url),
  }));

  return (
    <main className="main results">
      <Breadcrumbs
        items={[
          { label: "Dashboard", to: "/dashboard" },
          { label: "History", to: "/history" },
          {
            label: patient.full_name,
            to: `/patients/${patient.id.toLowerCase()}`,
          },
          { label: screening.id },
        ]}
      />

      <PatientStrip
        name={patient.full_name}
        items={[
          {
            label: "Patient",
            value:
              patient.age == null
                ? patient.full_name
                : `${patient.full_name}, ${patient.age}`,
          },
          { label: "Patient ID", value: patient.id },
          { label: "Eye", value: EYE_LABELS[eye] },
          { label: "Date", value: formatDate(screening.created_at) },
          { label: "Screening ID", value: screening.id },
        ]}
      >
        <Button
          variant="secondary"
          icon={UserRound}
          to={`/patients/${patient.id.toLowerCase()}`}
        >
          View patient
        </Button>
        <Button icon={FileText} to={`/results/${screening.id}/record`}>
          View full record
        </Button>
      </PatientStrip>

      <div className="results__layout">
        <HeatmapPanel photoUrl={assetUrl(image.url)} conditions={conditions} />

        <div className="results__conditions">
          <h2 className="h3 results__overall">
            Overall result:{" "}
            <span
              className={`results__overall-value results__overall-value--${screening.overall_result}`}
            >
              {RESULT_LABELS[screening.overall_result]}
            </span>
          </h2>

          {conditions.map((item) => {
            const direction =
              item.calibrated_score >= item.threshold ? "Above" : "Below";

            return (
              <Card
                key={item.condition}
                title={CONDITION_LABELS[item.condition]}
                aside={<ResultChip result={item.result} />}
              >
                {item.calibrated_score == null ? (
                  <p className="body-rg results__muted">{item.flag_reason}</p>
                ) : (
                  <div className="results__condition">
                    <div className="results__ring">
                      <RiskRing
                        value={item.calibrated_score}
                        result={item.result}
                        marker={item.threshold}
                      />
                    </div>
                    <div>
                      <p className="body-semibold">
                        Risk {toPercent(item.calibrated_score)}
                      </p>
                      <p className="body-rg results__muted">
                        {direction} the {toPercent(item.threshold)} referral
                        threshold
                        {item.result === "uncertain"
                          ? ", result uncertain"
                          : ""}
                        .
                      </p>
                    </div>
                  </div>
                )}
              </Card>
            );
          })}
        </div>
      </div>
    </main>
  );
}

export default Results;
