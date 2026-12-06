import { useEffect, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router-dom";
import Alert from "../components/Alert.jsx";
import FundusPreview from "../components/upload/FundusPreview.jsx";
import Loader from "../components/Loader.jsx";
import PageHeader from "../components/PageHeader.jsx";
import ScreeningForm from "../components/upload/ScreeningForm.jsx";
import { apiDelete, apiGet, apiPost, apiUpload } from "../services/api.js";
import "../styles/upload.css";

const EYES = ["right", "left"];

const NO_PHOTOS = { right: null, left: null };

function getQualityReason(image) {
  return image?.quality_status === "failed" ? image.quality_reason : null;
}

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
  const [loadError, setLoadError] = useState(null);
  const [pickedPatient, setPickedPatient] = useState(null);
  const [files, setFiles] = useState(NO_PHOTOS);
  const [previews, setPreviews] = useState(NO_PHOTOS);
  const [images, setImages] = useState(NO_PHOTOS);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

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
        if (!ignore) setLoadError(error.message);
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

  const qualityReasons = {
    right: getQualityReason(images.right),
    left: getQualityReason(images.left),
  };

  function discardImage(eye) {
    if (images[eye]) apiDelete(`/images/${images[eye].id}`).catch(() => {});
    setImages((current) => ({ ...current, [eye]: null }));
  }

  function handlePatientChange(id) {
    EYES.forEach(discardImage);
    setPickedPatient({ key: location.key, id });
    setErrors((current) => ({ ...current, patient: null }));
  }

  function handleFileChange(eye, newFile) {
    if (previews[eye]) URL.revokeObjectURL(previews[eye]);

    discardImage(eye);
    setFiles((current) => ({ ...current, [eye]: newFile }));
    setPreviews((current) => ({
      ...current,
      [eye]: newFile ? URL.createObjectURL(newFile) : null,
    }));
    if (newFile) setErrors((current) => ({ ...current, photos: null }));
    setSubmitError(null);
  }

  async function uploadImage(eye) {
    if (images[eye]) return images[eye];

    const formData = new FormData();
    formData.append("file", files[eye]);
    formData.append("patient_id", patientId);
    formData.append("eye", eye);

    const image = await apiUpload("/images", formData);
    setImages((current) => ({ ...current, [eye]: image }));

    return image;
  }

  async function handleSubmit() {
    const selectedEyes = EYES.filter((eye) => files[eye]);

    const newErrors = {
      patient: patientId ? null : "Select the patient you are screening.",
      photos: selectedEyes.length ? null : "Add a photo for at least one eye.",
    };

    setErrors(newErrors);
    if (newErrors.patient || newErrors.photos) return;

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const uploaded = {};

      for (const eye of selectedEyes) {
        uploaded[eye] = await uploadImage(eye);
      }

      const failedEyes = selectedEyes.filter(
        (eye) => uploaded[eye].quality_status === "failed",
      );

      if (failedEyes.length > 0) return;

      const screenings = [];

      for (const eye of selectedEyes) {
        const screening = await apiPost("/screenings", {
          patient_id: patientId,
          eye,
          image_id: uploaded[eye].id,
        });
        screenings.push(screening);
      }

      navigate(
        screenings.length === 1
          ? `/results/${screenings[0].id}`
          : `/patients/${patientId}`,
      );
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

      {loadError && (
        <Alert title="Could not load your patients">{loadError}</Alert>
      )}

      {submitError && (
        <Alert title="Could not screen this photo">{submitError}</Alert>
      )}

      <div className="upload__grid">
        <div className="upload__left">
          <FundusPreview src={previews.right} eyeLabel="Right eye (OD)" />
          <FundusPreview src={previews.left} eyeLabel="Left eye (OS)" />
        </div>

        <ScreeningForm
          patients={patients}
          patientId={patientId}
          onPatientChange={handlePatientChange}
          files={files}
          qualityReasons={qualityReasons}
          onFileChange={handleFileChange}
          errors={errors}
          isSubmitting={isSubmitting}
          onSubmit={handleSubmit}
        />
      </div>
    </main>
  );
}

export default Upload;
