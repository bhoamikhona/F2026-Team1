import { useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import Alert from "../components/Alert.jsx";
import FundusPreview from "../components/upload/FundusPreview.jsx";
import InfoNote from "../components/InfoNote.jsx";
import Loader from "../components/Loader.jsx";
import PageHeader from "../components/PageHeader.jsx";
import ScreeningForm from "../components/upload/ScreeningForm.jsx";
import { apiDelete, apiGet, apiPost, apiUpload } from "../services/api.js";
import "../styles/upload.css";

const EYE_TO_API = { OD: "right", OS: "left" };

function Upload() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();

  const requestedId = (
    searchParams.get("patient") ??
    location.state?.patientId ??
    ""
  ).toUpperCase();

  const [patients, setPatients] = useState([]);
  const [isLoadingPatients, setIsLoadingPatients] = useState(true);
  const [pickedPatient, setPickedPatient] = useState(null);
  const [eye, setEye] = useState("OD");
  const [file, setFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [imageId, setImageId] = useState(null);
  const [qualityReason, setQualityReason] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState(null);

  useEffect(() => {
    let ignore = false;

    apiGet("/patients")
      .then((data) => {
        if (ignore) return;

        setPatients(
          data.map((p) => ({ id: p.id, name: p.full_name, age: p.age })),
        );
      })
      .catch((error) => {
        if (!ignore) setSubmitError(error.message);
      })
      .finally(() => {
        if (!ignore) setIsLoadingPatients(false);
      });

    return () => {
      ignore = true;
    };
  }, []);

  const patientId =
    pickedPatient?.key === location.key
      ? pickedPatient.id
      : patients.some((p) => p.id === requestedId)
        ? requestedId
        : "";

  function handlePatientChange(id) {
    setPickedPatient({ key: location.key, id });
  }

  const canSubmit = Boolean(
    patientId && file && !qualityReason && !isSubmitting,
  );

  function discardImage() {
    if (imageId) apiDelete(`/images/${imageId}`).catch(() => {});
    setImageId(null);
  }

  function handleFileChange(newFile) {
    if (previewUrl) URL.revokeObjectURL(previewUrl);

    discardImage();
    setFile(newFile);
    setPreviewUrl(newFile ? URL.createObjectURL(newFile) : null);
    setQualityReason(null);
    setSubmitError(null);
  }

  function handleReset() {
    handleFileChange(null);
  }

  async function handleSubmit() {
    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("patient_id", patientId);
      formData.append("eye", EYE_TO_API[eye]);

      const image = await apiUpload("/images", formData);
      setImageId(image.id);

      if (image.quality_status === "failed") {
        setQualityReason(image.quality_reason);
        return;
      }

      const screening = await apiPost("/screenings", {
        patient_id: patientId,
        eye: EYE_TO_API[eye],
        image_id: image.id,
      });

      navigate(`/results/${screening.id}`);
    } catch (error) {
      setSubmitError(error.message);
    } finally {
      setIsSubmitting(false);
    }
  }

  if (isLoadingPatients) {
    return (
      <main className="main">
        <Loader label="Loading patients" />
      </main>
    );
  }

  return (
    <main className="main">
      <PageHeader eyebrow="Clinical triage intake" title="New screening" />

      {submitError && (
        <Alert title="Could not screen this photo">{submitError}</Alert>
      )}

      <div className="upload__grid">
        <div className="upload__left">
          <FundusPreview src={previewUrl} />
          <InfoNote>
            DUAL flags eyes that may need a specialist review for cataract or
            glaucoma. It does not diagnose. Every Refer or Uncertain result
            needs a full eye examination.
          </InfoNote>
        </div>

        <ScreeningForm
          patients={patients}
          patientId={patientId}
          onPatientChange={handlePatientChange}
          eye={eye}
          onEyeChange={setEye}
          file={file}
          onFileChange={handleFileChange}
          qualityReason={qualityReason}
          onReset={handleReset}
          canSubmit={canSubmit}
          onSubmit={handleSubmit}
        />
      </div>
    </main>
  );
}

export default Upload;
