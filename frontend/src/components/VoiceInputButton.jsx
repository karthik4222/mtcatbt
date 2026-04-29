import { Mic, MicOff } from "lucide-react";

export default function VoiceInputButton({ supported, isListening, onStart, onStop }) {
  if (!supported) return null;

  return (
    <button
      type="button"
      onClick={isListening ? onStop : onStart}
      className={`inline-flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold transition ${
        isListening
          ? "bg-rose-200 text-rose-900 hover:bg-rose-300"
          : "bg-emerald-100 text-emerald-900 hover:bg-emerald-200"
      }`}
      title="Speak your message"
    >
      {isListening ? <MicOff size={16} /> : <Mic size={16} />}
      {isListening ? "Stop" : "Voice"}
    </button>
  );
}

