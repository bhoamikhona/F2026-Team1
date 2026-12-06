import { ArrowLeft, ArrowRight } from "lucide-react";
import "../styles/pagination.css";

function getPages(page, pageCount) {
  if (pageCount <= 7) {
    return Array.from({ length: pageCount }, (_, i) => i + 1);
  }

  const pages = new Set([1, pageCount, page - 1, page, page + 1]);
  const sorted = [...pages]
    .filter((p) => p >= 1 && p <= pageCount)
    .sort((a, b) => a - b);

  return sorted.flatMap((p, i) =>
    i > 0 && p - sorted[i - 1] > 1 ? ["gap-" + p, p] : [p],
  );
}

function Pagination({ page, pageCount, onPageChange, label = "Pagination" }) {
  if (pageCount <= 1) return null;

  return (
    <nav className="pagination" aria-label={label}>
      <button
        type="button"
        className="pagination__step caption-md"
        onClick={() => onPageChange(page - 1)}
        disabled={page === 1}
      >
        <ArrowLeft size={16} aria-hidden />
        Prev
      </button>

      {getPages(page, pageCount).map((p) =>
        typeof p === "string" ? (
          <span key={p} className="pagination__gap caption-md" aria-hidden>
            …
          </span>
        ) : (
          <button
            key={p}
            type="button"
            className={`pagination__page caption-md${p === page ? " pagination__page--current" : ""}`}
            onClick={() => onPageChange(p)}
            aria-current={p === page ? "page" : undefined}
          >
            {p}
          </button>
        ),
      )}

      <button
        type="button"
        className="pagination__step caption-md"
        onClick={() => onPageChange(page + 1)}
        disabled={page === pageCount}
      >
        Next
        <ArrowRight size={16} aria-hidden />
      </button>
    </nav>
  );
}

export default Pagination;
