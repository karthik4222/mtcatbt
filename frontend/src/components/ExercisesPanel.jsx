function speak(text) {
  if (!("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-US";
  utterance.rate = 0.9;
  window.speechSynthesis.speak(utterance);
}

export default function ExercisesPanel({ exercises, onComplete }) {
  return (
    <section className="glass-card rounded-2xl p-4 shadow-calm">
      <h3 className="font-serif text-xl text-pine">Guided Exercises</h3>
      <div className="mt-3 grid gap-3">
        {exercises.map((exercise) => (
          <article key={exercise.slug} className="rounded-xl border border-emerald-900/10 bg-white/75 p-3">
            <h4 className="text-sm font-semibold text-pine">{exercise.title}</h4>
            <p className="mt-1 text-xs text-slate-600">{exercise.summary}</p>
            <ol className="mt-2 list-decimal space-y-1 pl-5 text-xs text-slate-700">
              {exercise.instructions.map((step, idx) => (
                <li key={`${exercise.slug}-${idx}`}>{step}</li>
              ))}
            </ol>
            <div className="mt-3 flex gap-2">
              <button
                type="button"
                onClick={() => exercise.audio_text && speak(exercise.audio_text)}
                className="rounded-lg bg-amber-100 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-200"
              >
                Play Audio
              </button>
              <button
                type="button"
                onClick={() => onComplete(exercise.slug)}
                className="rounded-lg bg-emerald-100 px-3 py-1.5 text-xs font-semibold text-emerald-900 hover:bg-emerald-200"
              >
                Mark Complete
              </button>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

