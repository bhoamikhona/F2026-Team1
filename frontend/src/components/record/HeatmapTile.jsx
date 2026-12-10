import ResultChip from "../ResultChip.jsx";
import "../../styles/record/heatmap-tile.css";

function HeatmapTile({ title, description, result, imageUrl }) {
  return (
    <div className="heatmap-tile">
      {imageUrl ? (
        <img
          className="heatmap-tile__image"
          src={imageUrl}
          alt={`${title} overlaid on the fundus photo`}
        />
      ) : (
        <div className="heatmap-tile__image heatmap-tile__image--empty" />
      )}

      <div className="heatmap-tile__text">
        <h3 className="heatmap-tile__title body-semibold">{title}</h3>
        <p className="heatmap-tile__description body-rg">{description}</p>
        <ResultChip result={result} />
      </div>
    </div>
  );
}

export default HeatmapTile;
