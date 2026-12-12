import { useParams } from "react-router-dom";
import {
  CheckCircle2,
  AlertTriangle,
  Printer,
  UserRound,
  Plus,
} from "lucide-react";
import Button from "../components/Button.jsx";
import Breadcrumbs from "../components/Breadcrumbs.jsx";
import Chip from "../components/Chip.jsx";
import ConditionCard from "../components/ConditionCard.jsx";
import Loader from "../components/Loader.jsx";
import PatientStrip from "../components/PatientStrip.jsx";
import PageHeader from "../components/PageHeader.jsx";
import TextLink from "../components/TextLink.jsx";
import ConditionDetail from "../components/record/ConditionDetail.jsx";
import HeatmapTile from "../components/record/HeatmapTile.jsx";
import { useScreening } from "../hooks/useScreening.js";
import { assetUrl } from "../services/api.js";
import "../styles/record/record.css";
import { EYE_LABELS, CONDITION_LABELS } from "../data/labels.js";
import { formatDate } from "../utils/format.js";

const INFLUENCE = {
  no_concern: "Low influence intensity",
  refer: "Elevated influence pattern",
  uncertain: "Influence unclear",
};

function RecordMessage({ children }) {
  return (
    <main className="main record">
      <div>
        <TextLink to="/history">Back to History</TextLink>
      </div>
      <p className="body-md">{children}</p>
    </main>
  );
}

function Record() {
  const { id } = useParams();
  const { screening, error, isLoading } = useScreening(id);

  if (isLoading) {
    return (
      <main className="main record">
        <Loader label="Loading screening record" />
      </main>
    );
  }

  if (error?.status === 404) {
    return <RecordMessage>Screening {id} was not found.</RecordMessage>;
  }

  if (error) {
    return (
      <RecordMessage>
        Could not load screening {id}. {error.message}
      </RecordMessage>
    );
  }

  if (screening.skipped) {
    return (
      <RecordMessage>
        This eye was skipped, so there is no record to show.
      </RecordMessage>
    );
  }

  const { patient, eye, image, model_version, conditions } = screening;
  const qualityPassed = image.quality_status === "passed";

  return (
    <main className="main record">
      <Breadcrumbs
        items={[
          { label: "Dashboard", to: "/dashboard" },
          { label: "History", to: "/history" },
          {
            label: patient.full_name,
            to: `/patients/${patient.id.toLowerCase()}`,
          },
          { label: screening.id, to: `/results/${screening.id}` },
          { label: "Full record" },
        ]}
      />

      <PageHeader title={`Screening Record: ${screening.id}`} />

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
        ]}
      >
        <Button
          variant="secondary"
          icon={UserRound}
          to={`/patients/${patient.id.toLowerCase()}`}
        >
          View patient
        </Button>
        <Button
          variant="secondary"
          icon={Printer}
          href={assetUrl(`/screenings/${screening.id}/export`)}
        >
          Export summary
        </Button>
        <Button icon={Plus} to={`/upload?patient=${patient.id}`}>
          New screening
        </Button>
      </PatientStrip>

      <section className="record__section">
        <h2 className="h2">Condition scores</h2>
        <div className="record__conditions">
          {conditions.map((item) => (
            <ConditionCard
              key={item.condition}
              eyebrow="Condition"
              condition={CONDITION_LABELS[item.condition]}
              result={item.result}
            >
              <ConditionDetail item={item} isExample={model_version.is_mock} />
            </ConditionCard>
          ))}
        </div>
      </section>

      <div className="record__quality">
        {qualityPassed ? (
          <CheckCircle2
            className="record__quality-icon record__quality-icon--passed"
            size={20}
            aria-hidden
          />
        ) : (
          <AlertTriangle
            className="record__quality-icon record__quality-icon--failed"
            size={20}
            aria-hidden
          />
        )}
        <span className="body-semibold">Image quality check:</span>
        <Chip tone={qualityPassed ? "success" : "danger"} mono>
          {qualityPassed ? "Passed" : "Failed"}
        </Chip>
      </div>

      <section className="record__section">
        <h2 className="h2">Model heatmaps</h2>
        <div className="record__heatmaps">
          {conditions.map((item) => (
            <HeatmapTile
              key={item.condition}
              title={`${CONDITION_LABELS[item.condition]} heatmap`}
              description={
                item.heatmap_url
                  ? INFLUENCE[item.result]
                  : "Heatmap unavailable for this result."
              }
              result={item.result}
              imageUrl={assetUrl(item.heatmap_url)}
            />
          ))}
        </div>
      </section>
    </main>
  );
}

export default Record;
