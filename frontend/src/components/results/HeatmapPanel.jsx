import { useState } from "react";
import { Layers } from "lucide-react";
import Card from "../Card";
import Loader from "../Loader";
import SegmentedControl from "../SegmentedControl";
import "../../styles/results/heatmap-panel.css";

const CONDITION_LABELS = { cataract: "Cataract", glaucoma: "Glaucoma" };

function HeatmapPanel({ conditions, photoUrl }) {
  const [selected, setSelected] = useState(conditions[0].condition);
  const [status, setStatus] = useState({});

  const views = [
    { value: "original", label: "Original", url: photoUrl },
    ...conditions.map((item) => ({
      value: item.condition,
      label: CONDITION_LABELS[item.condition],
      url: item.heatmap_url,
    })),
  ];

  const current = views.find((view) => view.value === selected);
  const currentStatus = current.url ? status[current.value] : "error";

  function handleStatus(value, nextStatus) {
    setStatus((previous) => ({ ...previous, [value]: nextStatus }));
  }

  return (
    <Card
      title="Fundus image"
      aside={
        <SegmentedControl
          label="Image view"
          options={views.map(({ value, label }) => ({ value, label }))}
          value={selected}
          onChange={setSelected}
        />
      }
    >
      <div
        className={`heatmap-panel__canvas ${
          currentStatus === "error" ? "heatmap-panel__canvas--empty" : ""
        }`}
      >
        {views.map(
          (view) =>
            view.url &&
            status[view.value] !== "error" && (
              <img
                key={view.value}
                className={`heatmap-panel__image ${
                  view.value === selected && status[view.value] === "loaded"
                    ? "heatmap-panel__image--visible"
                    : ""
                }`}
                src={view.url}
                alt={
                  view.value === "original"
                    ? "Original fundus photo"
                    : `${view.label} heatmap overlaid on the fundus photo`
                }
                onLoad={() => handleStatus(view.value, "loaded")}
                onError={() => handleStatus(view.value, "error")}
              />
            ),
        )}

        {currentStatus === undefined && (
          <div className="heatmap-panel__overlay">
            <Loader label={`Loading ${current.label.toLowerCase()} image`} />
          </div>
        )}

        {currentStatus === "error" && (
          <div className="heatmap-panel__placeholder">
            <Layers size={24} aria-hidden="true" />
            <p className="body-md">Image unavailable for this result</p>
          </div>
        )}
      </div>
    </Card>
  );
}

export default HeatmapPanel;
