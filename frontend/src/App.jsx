import { useEffect, useMemo, useState } from "react";

import {
  clearTokens,
  completeExercise,
  fetchChatHistory,
  fetchChatHistoryMe,
  fetchDashboard,
  fetchDashboardMe,
  fetchExercises,
  fetchMe,
  hasStoredAccessToken,
  login,
  logout as logoutRequest,
  sendChatMessage,
  signup,
  storeTokens,
  submitCheckIn,
} from "./api/client";
import AnonymousToggle from "./components/AnonymousToggle";
import AuthCard from "./components/AuthCard";
import ChatWindow from "./components/ChatWindow";
import DailyCheckInCard from "./components/DailyCheckInCard";
import Dashboard from "./components/Dashboard";
import DisclaimerBanner from "./components/DisclaimerBanner";
import ExercisesPanel from "./components/ExercisesPanel";
import { useSpeechToText } from "./hooks/useSpeechToText";

const SESSION_STORAGE_KEY = "mindcare_session_id";
const ANON_STORAGE_KEY = "mindcare_anonymous_mode";

const WELCOME_MESSAGE = {
  sender: "bot",
  text: "Hello, I am MindCare. I am here to listen and support you. How are you feeling right now?",
  created_at: new Date().toISOString(),
  mood_label: "neutral",
};

function createSessionId() {
  if (crypto?.randomUUID) return crypto.randomUUID();
  return `session-${Date.now()}`;
}

function deriveLatestMoodFromMessages(messages) {
  if (!Array.isArray(messages) || messages.length === 0) return "neutral";
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const item = messages[index];
    if (item?.sender === "user" && item?.mood_label) {
      return item.mood_label;
    }
  }
  return "neutral";
}

export default function App() {
  const [sessionId, setSessionId] = useState(localStorage.getItem(SESSION_STORAGE_KEY) || "");
  const [anonymousMode, setAnonymousMode] = useState(
    localStorage.getItem(ANON_STORAGE_KEY) !== "false"
  );
  const [authUser, setAuthUser] = useState(null);

  const [messages, setMessages] = useState([WELCOME_MESSAGE]);
  const [moodLabel, setMoodLabel] = useState("neutral");
  const [dashboard, setDashboard] = useState(null);
  const [exercises, setExercises] = useState([]);
  const [isSending, setIsSending] = useState(false);
  const [isSubmittingCheckin, setIsSubmittingCheckin] = useState(false);
  const [voiceDraft, setVoiceDraft] = useState("");

  const speech = useSpeechToText({
    onResult: (transcript) => {
      setVoiceDraft((current) => (current ? `${current} ${transcript}` : transcript));
    },
  });

  const effectiveSessionId = useMemo(() => {
    if (sessionId) return sessionId;
    return "";
  }, [sessionId]);

  const ensureSessionId = () => {
    if (effectiveSessionId) return effectiveSessionId;
    const created = createSessionId();
    setSessionId(created);
    localStorage.setItem(SESSION_STORAGE_KEY, created);
    return created;
  };

  const refreshDashboard = async (id, isAuthenticated = Boolean(authUser)) => {
    try {
      const data = isAuthenticated ? await fetchDashboardMe(30) : await fetchDashboard(id, 30);
      setDashboard(data);
    } catch (error) {
      // Dashboard fetch failure should not block the main flow.
    }
  };

  const loadAuthenticatedState = async () => {
    if (!hasStoredAccessToken()) {
      setAuthUser(null);
      return false;
    }
    try {
      const me = await fetchMe();
      setAuthUser(me);
      setAnonymousMode(false);
      return true;
    } catch (error) {
      clearTokens();
      setAuthUser(null);
      return false;
    }
  };

  const loadConversation = async (isAuthenticated, fallbackSessionId) => {
    if (isAuthenticated) {
      const historyData = await fetchChatHistoryMe();
      if (historyData.messages?.length) {
        setMessages(historyData.messages);
        setMoodLabel(deriveLatestMoodFromMessages(historyData.messages));
      } else {
        setMessages([WELCOME_MESSAGE]);
        setMoodLabel("neutral");
      }
      await refreshDashboard(undefined, true);
      return;
    }

    if (!fallbackSessionId) {
      setMessages([WELCOME_MESSAGE]);
      setMoodLabel("neutral");
      setDashboard(null);
      return;
    }
    const historyData = await fetchChatHistory(fallbackSessionId);
    if (historyData.messages?.length) {
      setMessages(historyData.messages);
      setMoodLabel(deriveLatestMoodFromMessages(historyData.messages));
    } else {
      setMessages([WELCOME_MESSAGE]);
      setMoodLabel("neutral");
    }
    await refreshDashboard(fallbackSessionId, false);
  };

  useEffect(() => {
    localStorage.setItem(ANON_STORAGE_KEY, String(anonymousMode));
  }, [anonymousMode]);

  useEffect(() => {
    const load = async () => {
      const [exerciseData] = await Promise.all([fetchExercises()]);
      setExercises(exerciseData);
      const authenticated = await loadAuthenticatedState();
      await loadConversation(authenticated, effectiveSessionId);
    };

    load().catch(() => {
      setMessages([WELCOME_MESSAGE]);
      setMoodLabel("neutral");
    });
  }, [effectiveSessionId]);

  const handleSend = async (text) => {
    setVoiceDraft("");
    const trimmed = text.trim();
    if (!trimmed) return;

    const optimisticUser = {
      sender: "user",
      text: trimmed,
      created_at: new Date().toISOString(),
    };
    setMessages((current) => [...current, optimisticUser]);
    setIsSending(true);
    try {
      const response = await sendChatMessage({
        session_id: authUser ? null : effectiveSessionId || null,
        message: trimmed,
        anonymous_mode: authUser ? false : anonymousMode,
      });

      if (!authUser && !effectiveSessionId && response.session_id) {
        setSessionId(response.session_id);
        localStorage.setItem(SESSION_STORAGE_KEY, response.session_id);
      }
      setMoodLabel(response.mood_label || "neutral");
      setMessages((current) => [
        ...current,
        {
          sender: "bot",
          text: response.reply,
          created_at: response.created_at || new Date().toISOString(),
          is_crisis: response.is_crisis,
          crisis_resources: response.crisis_resources || [],
        },
      ]);
      await refreshDashboard(response.session_id || effectiveSessionId, Boolean(authUser));
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          sender: "bot",
          text: error?.message || "I could not process that message right now. Please try again.",
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setIsSending(false);
    }
  };

  const handleCheckinSubmit = async ({ feeling_text, smile_text }) => {
    const sid = authUser ? null : ensureSessionId();
    setIsSubmittingCheckin(true);
    try {
      await submitCheckIn({
        session_id: sid,
        feeling_text,
        smile_text,
      });
      await refreshDashboard(sid || effectiveSessionId, Boolean(authUser));
    } finally {
      setIsSubmittingCheckin(false);
    }
  };

  const handleExerciseComplete = async (slug) => {
    const sid = authUser ? null : ensureSessionId();
    await completeExercise({ session_id: sid, exercise_slug: slug });
    await refreshDashboard(sid || effectiveSessionId, Boolean(authUser));
  };

  const handleSignup = async (payload) => {
    const data = await signup(payload);
    storeTokens(data.access_token, data.refresh_token);
    setAuthUser(data.user);
    setAnonymousMode(false);
    await loadConversation(true, "");
  };

  const handleLogin = async (payload) => {
    const data = await login(payload);
    storeTokens(data.access_token, data.refresh_token);
    setAuthUser(data.user);
    setAnonymousMode(false);
    await loadConversation(true, "");
  };

  const handleLogout = async () => {
    await logoutRequest();
    setAuthUser(null);
    setMoodLabel("neutral");
    if (effectiveSessionId) {
      await loadConversation(false, effectiveSessionId);
    } else {
      setMessages([WELCOME_MESSAGE]);
      setDashboard(null);
    }
  };

  return (
    <div className="mx-auto grid max-w-7xl gap-4 p-4 md:grid-cols-12 md:p-6">
      <div className="space-y-4 md:col-span-4">
        <h1 className="font-serif text-3xl text-pine md:text-4xl">
          MindCare
          <span className="mt-1 block font-sans text-sm font-medium uppercase tracking-[0.2em] text-slate-500">
            Mental Health Support Chatbot
          </span>
        </h1>
        <DisclaimerBanner />
        <AuthCard
          user={authUser}
          onSignup={handleSignup}
          onLogin={handleLogin}
          onLogout={handleLogout}
        />
        <AnonymousToggle
          value={authUser ? false : anonymousMode}
          onChange={setAnonymousMode}
          disabled={Boolean(authUser)}
        />
        <DailyCheckInCard onSubmit={handleCheckinSubmit} isSubmitting={isSubmittingCheckin} />
        <Dashboard dashboard={dashboard} />
      </div>

      <div className="space-y-4 md:col-span-8">
        <ChatWindow
          messages={messages}
          onSend={handleSend}
          isSending={isSending}
          moodLabel={moodLabel}
          voiceSupported={speech.supported}
          voiceListening={speech.isListening}
          onVoiceStart={speech.start}
          onVoiceStop={speech.stop}
          prefillText={voiceDraft}
        />
        <ExercisesPanel exercises={exercises} onComplete={handleExerciseComplete} />
      </div>
    </div>
  );
}
