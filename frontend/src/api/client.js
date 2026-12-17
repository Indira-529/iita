const API = "http://localhost:8000";

export async function api(path, options = {}) {
  const { skipAuthRedirect, ...fetchOptions } = options;
  const token = localStorage.getItem("iita_token");

  const res = await fetch(`${API}${path}`, {
    ...fetchOptions,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(fetchOptions.headers || {}),
    },
  });

  // An expired or invalid login: clear it and go to the login page.
  if (res.status === 401 && !skipAuthRedirect) {
    localStorage.removeItem("iita_token");
    localStorage.removeItem("iita_user");
    window.location.href = "/login";
    throw new Error("Your session has expired. Please log in again.");
  }

  if (!res.ok) {
    let message = `Request failed (HTTP ${res.status})`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
    } catch {
      /* the response had no JSON body */
    }
    throw new Error(message);
  }
  return res.json();
}
