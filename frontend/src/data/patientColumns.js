export const PATIENT_COLUMNS = [
  { key: "name", label: "Name", width: "2.2fr" },
  { key: "gender", label: "Gender", width: "0.9fr", hideBelow: "md" },
  { key: "age", label: "Age", width: "0.6fr", hideBelow: "sm" },
  { key: "phone", label: "Phone", width: "1.4fr", hideBelow: "lg" },
  { key: "email", label: "Email", width: "2.2fr", hideBelow: "xl" },
  { key: "overall", label: "Overall result", width: "1.5fr", type: "result" },
  {
    key: "open",
    label: "Open patient",
    width: "3.2rem",
    type: "chevron",
    align: "end",
    hidden: true,
  },
];
