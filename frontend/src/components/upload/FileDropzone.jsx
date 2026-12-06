import { useState } from "react";
import { Check, CloudUpload } from "lucide-react";
import Alert from "../Alert.jsx";
import Chip from "../Chip.jsx";
import "../../styles/upload/file-dropzone.css";

const ACCEPTED_TYPES = ["image/jpeg", "image/png"];

const EYE_LABELS = { right: "Right eye (OD)", left: "Left eye (OS)" };

const EYE_IN_NAME = {
  right: /(^|[^a-z])(right|od)([^a-z]|$)/i,
  left: /(^|[^a-z])(left|os)([^a-z]|$)/i,
};

function getEyeFromName(fileName) {
  const name = fileName.replace(/\.[^.]+$/, "");
  const isRight = EYE_IN_NAME.right.test(name);
  const isLeft = EYE_IN_NAME.left.test(name);

  if (isRight === isLeft) return null;
  return isRight ? "right" : "left";
}

function FileDropzone({ file, onFile, eye, label, hasError }) {
  const [isDragging, setIsDragging] = useState(false);
  const [error, setError] = useState(null);

  function handleFile(selectedFile) {
    if (!selectedFile) return;

    if (!ACCEPTED_TYPES.includes(selectedFile.type)) {
      setError({
        title: "Only JPG or PNG photos",
        text: "This file type can't be screened. Choose a JPG or PNG photo.",
      });
      return;
    }

    const nameEye = getEyeFromName(selectedFile.name);

    if (eye && nameEye && nameEye !== eye) {
      setError({
        title: "Wrong eye",
        text: `This file is named for the ${nameEye} eye. Add it under ${EYE_LABELS[nameEye]} instead.`,
      });
      return;
    }

    setError(null);
    onFile(selectedFile);
  }

  function handleChange(e) {
    handleFile(e.target.files[0]);
    e.target.value = "";
  }

  function handleDragOver(e) {
    e.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave() {
    setIsDragging(false);
  }

  function handleDrop(e) {
    e.preventDefault();
    setIsDragging(false);

    if (e.dataTransfer.files.length > 1) {
      setError({
        title: "Only one photo allowed",
        text: "Drop a single fundus photo for this eye.",
      });
      return;
    }

    handleFile(e.dataTransfer.files[0]);
  }

  return (
    <div>
      <label
        className={`dropzone${isDragging ? " dropzone--dragging" : ""}${error || hasError ? " dropzone--error" : ""}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
      >
        <input
          className="dropzone__input"
          type="file"
          accept="image/jpeg,image/png"
          aria-label={label}
          onChange={handleChange}
        />
        <span className="dropzone__icon">
          <CloudUpload size={24} aria-hidden />
        </span>
        <span className="body-semibold">Select fundus image</span>
        <span className="caption-rg dropzone__hint">
          Drag and drop the acquired fundus capture here or click to browse
        </span>
        {file ? (
          <Chip tone="success" icon={Check} mono>
            {file.name}
          </Chip>
        ) : (
          <Chip mono>JPG OR PNG</Chip>
        )}
      </label>

      {error && <Alert title={error.title}>{error.text}</Alert>}
    </div>
  );
}

export default FileDropzone;
