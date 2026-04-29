import { useState } from "react";

export default function DailyCheckInCard({ onSubmit, isSubmitting }) {
  const [feeling, setFeeling] = useState("");
  const [smile, setSmile] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!feeling.trim() || !smile.trim()) return;
    await onSubmit({ feeling_text: feeling.trim(), smile_text: smile.trim() });
    setFeeling("");
    setSmile("");
    setSubmitted(true);
  };

  return (
    <section className="glass-card rounded-2xl p-4 shadow-calm">
      <h3 className="font-serif text-xl text-pine">Daily Check-in</h3>
      <form className="mt-3 space-y-3" onSubmit={handleSubmit}>
        <label className="block text-sm font-medium text-slate-700">
          How are you feeling today?
          <textarea
            className="mt-1 w-full rounded-xl border border-emerald-900/10 p-2 text-sm outline-none focus:ring-2 focus:ring-emerald-500"
            rows={2}
            value={feeling}
            onChange={(e) => setFeeling(e.target.value)}
            required
          />
        </label>
        <label className="block text-sm font-medium text-slate-700">
          What is one thing that made you smile today?
          <textarea
            className="mt-1 w-full rounded-xl border border-emerald-900/10 p-2 text-sm outline-none focus:ring-2 focus:ring-emerald-500"
            rows={2}
            value={smile}
            onChange={(e) => setSmile(e.target.value)}
            required
          />
        </label>
        <button
          type="submit"
          disabled={isSubmitting}
          className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-50"
        >
          {isSubmitting ? "Saving..." : "Save Check-in"}
        </button>
        {submitted && (
          <p className="text-xs text-emerald-900">Check-in saved. Keep taking care of yourself.</p>
        )}
      </form>
    </section>
  );
}

