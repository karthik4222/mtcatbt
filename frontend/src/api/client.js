const rawBase = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";
const API_BASE = rawBase.replace(/\/$/, "");

const ACCESS_TOKEN_KEY = "mindcare_access_token";
const REFRESH_TOKEN_KEY = "mindcare_refresh_token";

function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY) || "";
}

function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY) || "";
}

export function storeTokens(accessToken, refreshToken) {
  if (accessToken) {
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  }
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
}

function assertObjectPayload(payload, actionName) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new Error(`${actionName} failed due to invalid request payload. Please refresh the page and try again.`);
  }
}

async function baseRequest(path, options = {}) {
  const mergedHeaders = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: mergedHeaders,
  });
  return response;
}

async function refreshAccessToken() {
  const refreshToken = getRefreshToken();
  if (!refreshToken) return null;
  const response = await baseRequest("/auth/refresh", {
    method: "POST",
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  if (!response.ok) {
    clearTokens();
    return null;
  }
  const data = await response.json();
  if (data.access_token) {
    storeTokens(data.access_token, refreshToken);
    return data.access_token;
  }
  return null;
}

async function request(path, options = {}, withAuth = false, retry = true) {
  const headers = { ...(options.headers || {}) };
  if (withAuth) {
    const accessToken = getAccessToken();
    if (accessToken) {
      headers.Authorization = `Bearer ${accessToken}`;
    }
  }

  const response = await baseRequest(path, { ...options, headers });
  if (response.status === 401 && withAuth && retry) {
    const newToken = await refreshAccessToken();
    if (newToken) {
      return request(path, options, withAuth, false);
    }
  }

  if (!response.ok) {
    let message = "Request failed";
    const raw = await response.text();
    try {
      const data = raw ? JSON.parse(raw) : {};
      if (typeof data?.detail === "string") {
        message = data.detail;
      } else if (Array.isArray(data?.detail) && data.detail.length > 0) {
        const first = data.detail[0];
        if (first?.msg) {
          message = first.msg;
          if (first?.loc?.includes("password") && first?.type?.includes("too_short")) {
            message = "Password must be at least 8 characters.";
          }
        }
      } else if (data?.message) {
        message = data.message;
      }
    } catch (error) {
      message = raw || message;
    }
    throw new Error(message);
  }
  return response.json();
}

export function sendChatMessage(payload) {
  assertObjectPayload(payload, "Chat");
  return request(
    "/chat/message",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export function fetchChatHistory(sessionId) {
  return request(`/chat/history/${sessionId}`);
}

export function fetchChatHistoryMe() {
  return request("/chat/history/me", {}, true);
}

export function submitCheckIn(payload) {
  assertObjectPayload(payload, "Check-in");
  return request(
    "/checkins",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export function fetchDashboard(sessionId, days = 30) {
  return request(`/dashboard/${sessionId}?days=${days}`);
}

export function fetchDashboardMe(days = 30) {
  return request(`/dashboard/me?days=${days}`, {}, true);
}

export function fetchExercises() {
  return request("/exercises");
}

export function completeExercise(payload) {
  assertObjectPayload(payload, "Exercise update");
  return request(
    "/exercises/complete",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export function signup(payload) {
  assertObjectPayload(payload, "Signup");
  return request("/auth/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function login(payload) {
  assertObjectPayload(payload, "Login");
  return request("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchMe() {
  return request("/auth/me", {}, true);
}

export async function logout() {
  const refreshToken = getRefreshToken();
  if (refreshToken) {
    try {
      await request(
        "/auth/logout",
        {
          method: "POST",
          body: JSON.stringify({ refresh_token: refreshToken }),
        },
        false
      );
    } catch (error) {
      // Local token cleanup still applies when server logout fails.
    }
  }
  clearTokens();
}

export function hasStoredAccessToken() {
  return Boolean(getAccessToken());
}
