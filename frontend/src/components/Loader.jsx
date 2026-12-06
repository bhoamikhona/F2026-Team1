import { MutatingDots } from "react-loader-spinner";
import "../styles/loader.css";

function Loader({ label = "Loading" }) {
  return (
    <div className="loader">
      <MutatingDots
        height="100"
        width="100"
        radius="12.5"
        color="currentColor"
        secondaryColor="currentColor"
        ariaLabel={label}
      />
    </div>
  );
}

export default Loader;
