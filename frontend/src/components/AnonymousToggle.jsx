export default function AnonymousToggle({ value, onChange, disabled = false }) {
  return (
    <label className="flex items-center justify-between rounded-xl border border-emerald-900/10 bg-white/75 px-4 py-3 text-sm">
      <span className="font-medium text-pine">Anonymous Mode</span>
      <button
        type="button"
        role="switch"
        aria-checked={value}
        disabled={disabled}
        onClick={() => onChange(!value)}
        className={`relative h-7 w-14 rounded-full transition ${
          value ? "bg-emerald-700" : "bg-slate-300"
        } ${disabled ? "cursor-not-allowed opacity-60" : ""}`}
      >
        <span
          className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition ${
            value ? "left-8" : "left-1"
          }`}
        />
      </button>
    </label>
  );
}
