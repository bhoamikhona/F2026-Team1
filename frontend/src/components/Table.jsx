import TableRow from "./TableRow";
import "../styles/table.css";

const BREAKPOINTS = ["xl", "lg", "md", "sm"];

function isVisibleAt(column, breakpoint) {
  if (!column.hideBelow) return true;
  return (
    BREAKPOINTS.indexOf(column.hideBelow) > BREAKPOINTS.indexOf(breakpoint)
  );
}

function getTemplate(columns) {
  return columns.map((column) => column.width ?? "1fr").join(" ");
}

function getTemplates(columns) {
  const templates = { "--columns-all": getTemplate(columns) };

  BREAKPOINTS.forEach((breakpoint) => {
    templates[`--columns-${breakpoint}`] = getTemplate(
      columns.filter((column) => isVisibleAt(column, breakpoint)),
    );
  });

  return templates;
}

function getHeadClass(column) {
  let className = column.hidden ? "sr-only" : "label-mono";
  if (column.hideBelow) className += ` table__col--hide-${column.hideBelow}`;
  return className;
}

function Table({ columns, rows, label, rowKey = "id", rowHref }) {
  return (
    <div className="table__wrap">
      <div
        className="table"
        role="table"
        aria-label={label}
        style={getTemplates(columns)}
      >
        <div className="table__head" role="row">
          {columns.map((column) => (
            <div
              key={column.key}
              role="columnheader"
              className={getHeadClass(column)}
            >
              {column.label}
            </div>
          ))}
        </div>

        {rows.map((row) => (
          <TableRow
            key={row[rowKey]}
            row={row}
            columns={columns}
            href={rowHref ? rowHref(row) : undefined}
          />
        ))}
      </div>
    </div>
  );
}

export default Table;
