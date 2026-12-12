import Loader from "./Loader.jsx";
import "../styles/loading-screen.css";

function LoadingScreen({ title, message }) {
  return (
    <div className="loading-screen" role="status" aria-live="polite">
      <Loader label={title} />
      <div className="loading-screen__text">
        <p className="loading-screen__title">{title}</p>
        {message && (
          <p className="body-rg loading-screen__message">{message}</p>
        )}
      </div>
    </div>
  );
}

export default LoadingScreen;
