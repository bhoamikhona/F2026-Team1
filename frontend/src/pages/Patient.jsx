import { useState } from "react";
import { useParams } from "react-router-dom";
import { Download, Plus } from "lucide-react";
import Breadcrumbs from "../components/Breadcrumbs.jsx";
import Button from "../components/Button.jsx";
import InfoNote from "../components/InfoNote.jsx";
import Loader from "../components/Loader.jsx";
import PageHeader from "../components/PageHeader.jsx";
import Pagination from "../components/Pagination.jsx";
import PatientStrip from "../components/PatientStrip.jsx";
import Table from "../components/Table.jsx";
import TextLink from "../components/TextLink.jsx";
import EyeSummaryCard from "../components/patient/EyeSummaryCard.jsx";
import { PATIENT_SCREENING_COLUMNS } from "../data/screeningColumns.js";
import { useApi } from "../hooks/useApi.js";
import { assetUrl } from "../services/api.js";
import { formatDate } from "../utils/format.js";
import "../styles/patient/patient.css";

const PAGE_SIZE = 5;

const SEX_LABELS = { female: "Female", male: "Male", other: "Other" };

function getEyesScreened(latest) {
  if (latest.right && latest.left) return "Both";
  if (latest.right) return "Right only";
  if (latest.left) return "Left only";
  return "None";
}

function PatientMessage({ children }) {
  return (
    <main className="main patient">
      <div>
        <TextLink to="/history">Back to history</TextLink>
      </div>
      <p className="body-md">{children}</p>
    </main>
  );
}

function Patient() {
  const { id: rawId } = useParams();
  const id = rawId?.toUpperCase();
  const [page, setPage] = useState(1);

  const {
    data: detail,
    error,
    isLoading,
  } = useApi(`/patients/${encodeURIComponent(id)}`);
  const { data: screenings, isLoading: isLoadingScreenings } = useApi(
    `/patients/${encodeURIComponent(id)}/screenings`,
  );

  if (isLoading || isLoadingScreenings) {
    return (
      <main className="main patient">
        <Loader label="Loading patient" />
      </main>
    );
  }

  if (error?.status === 404) {
    return <PatientMessage>Patient {id} was not found.</PatientMessage>;
  }

  if (error) {
    return (
      <PatientMessage>
        Could not load patient {id}. {error.message}
      </PatientMessage>
    );
  }

  const { patient, last_encounter, latest } = detail;
  const allScreenings = screenings ?? [];
  const pageCount = Math.ceil(allScreenings.length / PAGE_SIZE);
  const currentPage = Math.min(page, pageCount || 1);
  const firstIndex = (currentPage - 1) * PAGE_SIZE;
  const pageRows = allScreenings.slice(firstIndex, firstIndex + PAGE_SIZE);

  return (
    <main className="main patient">
      <Breadcrumbs
        items={[
          { label: "Dashboard", to: "/dashboard" },
          { label: "My patients", to: "/patients" },
          { label: patient.full_name },
        ]}
      />

      <PageHeader title="Patient profile" />

      <PatientStrip
        name={patient.full_name}
        items={[
          { label: "Patient", value: patient.full_name },
          { label: "Patient ID", value: patient.id },
          { label: "Age", value: patient.age ?? "—" },
          { label: "Sex", value: SEX_LABELS[patient.sex] ?? "—" },
          { label: "Eyes screened", value: getEyesScreened(latest) },
          {
            label: "Last encounter",
            value: last_encounter ? formatDate(last_encounter) : "None yet",
          },
        ]}
      >
        <Button
          variant="secondary"
          icon={Download}
          href={assetUrl(`/patients/${patient.id}/export`)}
        >
          Export Dossier
        </Button>
        <Button icon={Plus} to={`/upload?patient=${patient.id}`}>
          New screening
        </Button>
      </PatientStrip>

      <section className="patient__section">
        <h2 className="h2">Latest Bilateral Screenings</h2>
      </section>

      <div className="patient__eyes">
        <EyeSummaryCard
          eye="right"
          screening={latest.right}
          patientId={patient.id}
        />
        <EyeSummaryCard
          eye="left"
          screening={latest.left}
          patientId={patient.id}
        />
      </div>

      <InfoNote>
        Each eye is screened, processed, and reported separately to adhere to
        standard bilateral clinical auditing protocols.
      </InfoNote>

      <section className="patient__section">
        <h2 className="h2">All screenings for this patient</h2>
        {allScreenings.length > 0 ? (
          <>
            <Table
              label="All screenings for this patient"
              columns={PATIENT_SCREENING_COLUMNS}
              rows={pageRows}
              rowHref={(row) => `/results/${row.id}`}
            />
            <div className="patient__footer">
              <p className="patient__count mono-meta">
                Showing {firstIndex + 1}–{firstIndex + pageRows.length} of{" "}
                {allScreenings.length}{" "}
                {allScreenings.length === 1 ? "screening" : "screenings"}
              </p>
              <Pagination
                page={currentPage}
                pageCount={pageCount}
                onPageChange={setPage}
                label="Screening pages"
              />
            </div>
          </>
        ) : (
          <p className="body-md">No screenings for this patient yet.</p>
        )}
      </section>
    </main>
  );
}

export default Patient;
