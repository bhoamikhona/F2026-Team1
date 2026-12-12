import { BarChart3 } from "lucide-react";
import { ThreeDots } from "react-loader-spinner";
import Alert from "../Alert.jsx";
import Button from "../Button.jsx";
import Card from "../Card.jsx";
import Dropdown from "../Dropdown.jsx";
import FileDropzone from "./FileDropzone.jsx";
import SummaryStrip from "../SummaryStrip.jsx";
import "../../styles/upload/screening-form.css";

const EYES = [
  { key: "right", label: "Right eye (OD)" },
  { key: "left", label: "Left eye (OS)" },
];

const ALERTS = {
  too_dark: {
    title: "Photo too dark to screen",
    text: (eye) =>
      `The photo is almost completely black. Retake it, or upload another photo of the ${eye} eye.`,
  },
  not_fundus: {
    title: "This doesn't look like a fundus photo",
    text: (eye) =>
      `Upload a full fundus photo of the ${eye} eye, straight from the camera.`,
  },
  cropped: {
    title: "This photo is a close-up, not a full fundus photo",
    text: (eye) =>
      `Upload the full photo of the ${eye} eye straight from the camera, with the dark border around the retina.`,
  },
  unreadable: {
    title: "This file can't be opened as a photo",
    text: (eye) =>
      `The file may be damaged or not a JPG or PNG. Upload another photo of the ${eye} eye.`,
  },
};

function ScreeningForm({
  patients,
  patientId,
  onPatientChange,
  files,
  qualityReasons,
  onFileChange,
  errors,
  isSubmitting,
  onSubmit,
}) {
  const patient = patients.find((p) => p.id === patientId);
  const patientLabel =
    patient && `${patient.id}, ${patient.name}, ${patient.age}`;
  const selectedEyes = EYES.filter((eye) => files[eye.key]);
  const eyeLabel =
    selectedEyes.length === 2 ? "Both eyes" : selectedEyes[0]?.label;
  const fileNames = selectedEyes.map((eye) => files[eye.key].name).join(", ");

  function handleSubmit(e) {
    e.preventDefault();
    onSubmit();
  }

  function renderEye(eye, index) {
    const file = files[eye.key];
    const alert = ALERTS[qualityReasons[eye.key]];
    const isLast = index === EYES.length - 1;

    return (
      <div key={eye.key} className="screening-form__step">
        <h3 id={`step-${eye.key}`} className="label-mono">
          Step {index + 2}: {eye.label}
        </h3>

        <FileDropzone
          file={file}
          eye={eye.key}
          label={`${eye.label} fundus photo`}
          hasError={Boolean(errors.photos || alert)}
          onFile={(newFile) => onFileChange(eye.key, newFile)}
        />

        {isLast && errors.photos && (
          <Alert title="No photo added">{errors.photos}</Alert>
        )}

        {alert && <Alert title={alert.title}>{alert.text(eye.key)}</Alert>}
      </div>
    );
  }

  return (
    <Card>
      <h2 className="h2 screening-form__title">Screening Configuration</h2>

      <form className="screening-form" onSubmit={handleSubmit} noValidate>
        <div
          className={`screening-form__step${errors.patient ? " screening-form__step--error" : ""}`}
        >
          <h3 id="step-patient" className="label-mono">
            Step 1: Select patient
          </h3>
          <Dropdown
            variant="select"
            label={patientLabel || "Select a patient"}
            value={patientId}
            onChange={onPatientChange}
            items={[
              { value: "", label: "Select a patient" },
              ...patients.map((p) => ({
                value: p.id,
                label: p.name,
                description: `Age ${p.age}`,
                meta: p.id,
              })),
            ]}
          />
          {errors.patient && (
            <Alert title="No patient selected">{errors.patient}</Alert>
          )}
        </div>

        {EYES.map(renderEye)}

        <SummaryStrip
          items={[
            { label: "Patient", value: patientLabel || "—" },
            { label: "Eye", value: eyeLabel || "—" },
            {
              label: "File name",
              value: fileNames || "No file selected",
              mono: true,
            },
          ]}
        />

        <Button
          type="submit"
          icon={isSubmitting ? undefined : BarChart3}
          fullWidth
          disabled={isSubmitting}
          aria-busy={isSubmitting}
        >
          {isSubmitting ? (
            <ThreeDots
              height="20"
              width="40"
              radius="4"
              color="currentColor"
              ariaLabel="Screening in progress"
            />
          ) : (
            "Start screening"
          )}
        </Button>
      </form>
    </Card>
  );
}

export default ScreeningForm;
