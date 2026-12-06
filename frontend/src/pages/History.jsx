import { useState } from "react";
import PageHeader from "../components/PageHeader";
import Pagination from "../components/Pagination";
import SearchBar from "../components/SearchBar";
import Loader from "../components/Loader";
import Select from "../components/Select";
import Table from "../components/Table";
import { SCREENING_COLUMNS } from "../data/screeningColumns.js";
import { useApi } from "../hooks/useApi.js";
import "../styles/history/history.css";

const PAGE_SIZE = 10;

function History() {
  const [patientId, setPatientId] = useState("");
  const [query, setQuery] = useState("");
  const [pageState, setPageState] = useState({ key: "", page: 1 });

  const { data: patients, isLoading: isLoadingPatients } = useApi("/patients");

  const params = new URLSearchParams();
  if (patientId) params.set("patient", patientId);
  if (query) params.set("query", query);
  const queryString = params.toString();

  const {
    data: screenings,
    error,
    isLoading,
  } = useApi(queryString ? `/screenings?${queryString}` : "/screenings");

  const allScreenings = screenings ?? [];
  const pageCount = Math.ceil(allScreenings.length / PAGE_SIZE);
  const page =
    pageState.key === queryString
      ? Math.min(pageState.page, pageCount || 1)
      : 1;
  const firstIndex = (page - 1) * PAGE_SIZE;
  const pageRows = allScreenings.slice(firstIndex, firstIndex + PAGE_SIZE);

  function handlePageChange(newPage) {
    setPageState({ key: queryString, page: newPage });
  }

  const patientOptions = [
    { value: "", label: "All patients" },
    ...(patients ?? []).map((patient) => ({
      value: patient.id,
      label: patient.full_name,
    })),
  ];

  if (!queryString && (isLoading || isLoadingPatients)) {
    return (
      <main className="main">
        <Loader label="Loading screenings" />
      </main>
    );
  }

  function renderContent() {
    if (isLoading) {
      return <Loader label="Loading screenings" />;
    }

    if (error) {
      return (
        <p className="history__empty body-md">
          Could not load screenings. {error.message}
        </p>
      );
    }

    if (screenings.length === 0) {
      return (
        <p className="history__empty body-md">
          {queryString
            ? "No screenings match your search."
            : "No screenings yet."}
        </p>
      );
    }

    return (
      <>
        <Table
          label="Past screenings"
          columns={SCREENING_COLUMNS}
          rows={pageRows}
          rowHref={(row) => `/results/${row.id}`}
        />
        <div className="history__footer">
          <p className="history__count mono-meta">
            Showing {firstIndex + 1}–{firstIndex + pageRows.length} of{" "}
            {allScreenings.length}{" "}
            {allScreenings.length === 1 ? "screening" : "screenings"}
          </p>
          <Pagination
            page={page}
            pageCount={pageCount}
            onPageChange={handlePageChange}
            label="Screening pages"
          />
        </div>
      </>
    );
  }

  return (
    <main className="main">
      <PageHeader
        title="History"
        subtitle="Past screenings for your patients, most recent first"
      />

      <div className="history__toolbar">
        <div className="history__search">
          <SearchBar
            id="history-search"
            label="Search screenings"
            placeholder="Search by patient name, patient ID or screening ID"
            onSearch={setQuery}
          />
        </div>

        <div className="history__filter">
          <label
            htmlFor="patient-filter"
            className="history__filter-label label-mono"
          >
            Filter:
          </label>
          <Select
            id="patient-filter"
            value={patientId}
            onChange={(event) => setPatientId(event.target.value)}
            options={patientOptions}
          />
        </div>
      </div>

      {renderContent()}
    </main>
  );
}

export default History;
