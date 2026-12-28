import { Search, X } from "lucide-react";

export default function SearchBar({
  value,
  onChange,
  onSubmit,
  onClear,
  placeholder = "Search...",
}) {
  const handleSubmit = (e) => {
    e.preventDefault();
    onSubmit();
  };

  return (
    <form className="search-bar" onSubmit={handleSubmit}>
      <div className="search-input-wrap">
        <Search size={18} />
        <input
          type="text"
          className="search-input"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
        />
      </div>
      <button type="submit" className="btn btn-primary">
        Search
      </button>
      {value && (
        <button
          type="button"
          className="btn btn-secondary"
          onClick={onClear}
          title="Clear search"
        >
          <X size={16} />
          Clear
        </button>
      )}
    </form>
  );
}
