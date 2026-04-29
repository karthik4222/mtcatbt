import { useState } from "react";

export default function AuthCard({ user, onSignup, onLogin, onLogout }) {
  const [mode, setMode] = useState("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const submit = async (event) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const normalized = {
        email: email.trim().toLowerCase(),
        password,
      };
      if (mode === "signup") {
        await onSignup(normalized);
      } else {
        await onLogin(normalized);
      }
      setEmail("");
      setPassword("");
    } catch (err) {
      setError(err?.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  if (user) {
    return (
      <section className="glass-card rounded-2xl p-4 shadow-calm">
        <h3 className="font-serif text-xl text-pine">Account</h3>
        <p className="mt-2 text-sm text-slate-700">Signed in as</p>
        <p className="text-sm font-semibold text-pine">{user.email}</p>
        <button
          type="button"
          onClick={onLogout}
          className="mt-3 rounded-xl bg-slate-800 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-900"
        >
          Logout
        </button>
      </section>
    );
  }

  return (
    <section className="glass-card rounded-2xl p-4 shadow-calm">
      <h3 className="font-serif text-xl text-pine">Login / Signup</h3>
      <div className="mt-3 flex gap-2">
        <button
          type="button"
          onClick={() => setMode("login")}
          className={`rounded-xl px-3 py-1.5 text-xs font-semibold ${
            mode === "login" ? "bg-emerald-700 text-white" : "bg-slate-200 text-slate-700"
          }`}
        >
          Login
        </button>
        <button
          type="button"
          onClick={() => setMode("signup")}
          className={`rounded-xl px-3 py-1.5 text-xs font-semibold ${
            mode === "signup" ? "bg-emerald-700 text-white" : "bg-slate-200 text-slate-700"
          }`}
        >
          Signup
        </button>
      </div>
      <form className="mt-3 space-y-3" onSubmit={submit}>
        <label className="block text-sm font-medium text-slate-700">
          Email
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
            className="mt-1 w-full rounded-xl border border-emerald-900/10 p-2 text-sm outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </label>
        <label className="block text-sm font-medium text-slate-700">
          Password
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            required
            className="mt-1 w-full rounded-xl border border-emerald-900/10 p-2 text-sm outline-none focus:ring-2 focus:ring-emerald-500"
          />
        </label>
        <p className="text-[11px] text-slate-500">Use at least 8 characters.</p>
        {error ? <p className="text-xs text-rose-700">{error}</p> : null}
        <button
          type="submit"
          disabled={loading}
          className="rounded-xl bg-emerald-700 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-800 disabled:opacity-50"
        >
          {loading ? "Please wait..." : mode === "signup" ? "Create Account" : "Login"}
        </button>
      </form>
    </section>
  );
}
