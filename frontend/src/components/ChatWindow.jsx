import { useEffect, useState } from "react";
import { Bot, UserRound } from "lucide-react";

import VoiceInputButton from "./VoiceInputButton";

function MessageBubble({ message }) {
  const isUser = message.sender === "user";
  return (
    <div className={`flex gap-3 ${isUser ? "justify-end" : "justify-start"}`}>
      {!isUser && (
        <div className="mt-1 rounded-full bg-emerald-900/10 p-2 text-emerald-800">
          <Bot size={16} />
        </div>
      )}
      <div
        className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-6 shadow-sm ${
          isUser ? "bg-emerald-800 text-white" : "bg-white text-slate-800"
        }`}
      >
        <p className="whitespace-pre-wrap">{message.text}</p>
        {message.is_crisis && message.crisis_resources?.length > 0 && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 p-3">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-rose-800">
              Emergency Resources
            </p>
            <ul className="space-y-1 text-xs text-rose-900">
              {message.crisis_resources.map((resource) => (
                <li key={resource.name}>
                  <strong>{resource.name}:</strong> {resource.contact}
                </li>
              ))}
            </ul>
          </div>
        )}
        <p className={`mt-2 text-[11px] ${isUser ? "text-emerald-100" : "text-slate-400"}`}>
          {new Date(message.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </p>
      </div>
      {isUser && (
        <div className="mt-1 rounded-full bg-emerald-800 p-2 text-white">
          <UserRound size={16} />
        </div>
      )}
    </div>
  );
}

export default function ChatWindow({
  messages,
  onSend,
  isSending,
  moodLabel,
  voiceSupported,
  voiceListening,
  onVoiceStart,
  onVoiceStop,
  prefillText,
}) {
  const [text, setText] = useState("");

  useEffect(() => {
    if (prefillText) {
      setText(prefillText);
    }
  }, [prefillText]);

  const submit = () => {
    const value = text.trim();
    if (!value || isSending) return;
    onSend(value);
    setText("");
  };

  return (
    <section className="glass-card flex h-[75vh] flex-col rounded-3xl p-4 shadow-calm md:p-6">
      <header className="mb-4 flex items-center justify-between">
        <h2 className="font-serif text-2xl text-pine">MindCare Chat</h2>
        <span className="rounded-full bg-emerald-100 px-3 py-1 text-xs font-semibold uppercase tracking-wide text-emerald-800">
          Mood: {moodLabel}
        </span>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto rounded-2xl bg-mint/25 p-4">
        {messages.map((message, index) => (
          <MessageBubble message={message} key={`${message.created_at}-${index}`} />
        ))}
        {messages.length === 0 && (
          <p className="rounded-xl bg-white px-4 py-3 text-sm text-slate-600">
            Share what is on your mind. This is a safe, non-judgmental space.
          </p>
        )}
      </div>

      <div className="mt-4 rounded-2xl border border-emerald-900/10 bg-white/80 p-3">
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Type how you are feeling..."
          rows={3}
          className="w-full resize-none rounded-xl border border-emerald-900/10 p-3 text-sm outline-none ring-emerald-600 transition focus:ring-2"
        />
        <div className="mt-3 flex items-center justify-between gap-2">
          <VoiceInputButton
            supported={voiceSupported}
            isListening={voiceListening}
            onStart={onVoiceStart}
            onStop={onVoiceStop}
          />
          <button
            type="button"
            onClick={submit}
            disabled={isSending}
            className="rounded-xl bg-pine px-4 py-2 text-sm font-semibold text-white transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {isSending ? "Sending..." : "Send"}
          </button>
        </div>
      </div>
    </section>
  );
}
