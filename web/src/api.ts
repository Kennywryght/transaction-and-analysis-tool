export class ApiError extends Error {
  constructor(readonly status: number, message: string) {
    super(message);
  }
}

let refreshing: Promise<boolean> | null = null;

function send(path: string, body?: object, method = "GET"): Promise<Response> {
  const binary = body instanceof Blob;
  return fetch(`/api/v1${path}`, {
    method,
    headers: body ? { "Content-Type": binary ? "application/octet-stream" : "application/json" } : {},
    body: binary ? body : body ? JSON.stringify(body) : undefined,
  });
}

/** Calls the API, renewing an expired access cookie once. */
export async function api<T = void>(path: string, body?: object, method?: string): Promise<T> {
  const verb = method ?? (body ? "POST" : "GET");
  let response = await send(path, body, verb);
  if (response.status === 401 && path !== "/auth/login") {
    refreshing ??= send("/auth/refresh", undefined, "POST")
      .then((r) => r.ok)
      .finally(() => (refreshing = null));
    if (await refreshing) response = await send(path, body, verb);
  }
  const text = await response.text();
  if (!response.ok) {
    let message = "Something went wrong. Try again.";
    try {
      const detail = JSON.parse(text).detail;
      message = typeof detail === "string" ? detail : "Check the email and other fields.";
    } catch {
      /* not JSON, for example when the server is down */
    }
    throw new ApiError(response.status, message);
  }
  return (text ? JSON.parse(text) : undefined) as T;
}
