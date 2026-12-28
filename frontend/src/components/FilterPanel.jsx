import { useState } from "react";
import { ChevronDown, ChevronUp, RotateCcw, SlidersHorizontal } from "lucide-react";

export default function FilterPanel({ fields, values, onChange, onReset }) {
  const [openMobile, setOpenMobile] = useState(false);

  return (
    <div className="filter-panel">
      <button
        type="button"
        className="btn btn-secondary btn-sm filter-toggle-mobile"
        onClick={() => setOpenMobile((prev) => !prev)}
      >
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <SlidersHorizontal size={15} />
          Filters
        </span>
        {openMobile ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
      </button>

      <div className={`filter-grid ${openMobile ? "" : "collapsed"}`}>
        {fields.map((field) => (
          <div key={field.name} className="filter-field">
            <label htmlFor={`filter-${field.name}`}>{field.label}</label>
            {field.type === "select" ? (
              <select
                id={`filter-${field.name}`}
                value={values[field.name] || ""}
                onChange={(e) => onChange(field.name, e.target.value)}
              >
                <option value="">All</option>
                {field.options.map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            ) : (
              <input
                id={`filter-${field.name}`}
                type={field.type || "text"}
                value={values[field.name] || ""}
                placeholder={field.placeholder || ""}
                onChange={(e) => onChange(field.name, e.target.value)}
              />
            )}
          </div>
        ))}

        <div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={onReset}
            style={{ width: "100%", justifyContent: "center" }}
          >
            <RotateCcw size={14} />
            Reset Filters
          </button>
        </div>
      </div>
    </div>
  );
}
