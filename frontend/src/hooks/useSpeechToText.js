import { useMemo, useRef, useState } from "react";

export function useSpeechToText({ onResult }) {
  const [isListening, setIsListening] = useState(false);
  const [supported] = useState(
    typeof window !== "undefined" &&
      ("SpeechRecognition" in window || "webkitSpeechRecognition" in window)
  );
  const recognitionRef = useRef(null);

  const recognition = useMemo(() => {
    if (!supported) return null;
    const Ctor = window.SpeechRecognition || window.webkitSpeechRecognition;
    const instance = new Ctor();
    instance.lang = "en-US";
    instance.interimResults = false;
    instance.maxAlternatives = 1;
    return instance;
  }, [supported]);

  const start = () => {
    if (!recognition || isListening) return;
    recognitionRef.current = recognition;
    recognition.onresult = (event) => {
      const transcript = event.results?.[0]?.[0]?.transcript?.trim() || "";
      if (transcript && onResult) onResult(transcript);
    };
    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);
    setIsListening(true);
    recognition.start();
  };

  const stop = () => {
    recognitionRef.current?.stop();
    setIsListening(false);
  };

  return { supported, isListening, start, stop };
}

