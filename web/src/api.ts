const BASE = "/api";
function token() { return localStorage.getItem("access_token") || ""; }
async function request(method: string, path: string, body?: unknown) {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  if (token()) headers["Authorization"] = `Bearer ${token()}`;
  const res = await fetch(`${BASE}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
  if (res.status === 401) { localStorage.removeItem("access_token"); window.dispatchEvent(new CustomEvent("auth:logout")); return; }
  if (!res.ok) { const err = await res.json().catch(() => ({ detail: res.statusText })); throw new Error(err.detail || "Request failed"); }
  return res.json();
}
export const auth = {
  register: (data: { phone: string; password: string; full_name: string }) => request("POST", "/auth/register", data).then(r => { localStorage.setItem("access_token", r.access_token); return r; }),
  login: (data: { phone: string; password: string }) => request("POST", "/auth/login", data).then(r => { localStorage.setItem("access_token", r.access_token); return r; }),
  logout: () => request("POST", "/auth/logout").finally(() => { localStorage.removeItem("access_token"); window.dispatchEvent(new CustomEvent("auth:logout")); }),
  isLoggedIn: () => !!token(),
};
export const hospitals = {
  list: (params?: Record<string, string>) =>
    request("GET", "/hospitals/" + (params ? "?" + new URLSearchParams(params).toString() : "")),
  get: (id: string) =>
    request("GET", "/hospitals/?search=" + encodeURIComponent(id)).then((r: any) => (r.items || [])[0] || null),
};
export const prices = { search: (params: Record<string, string>) => request("GET", "/prices/search?" + new URLSearchParams(params).toString()), compare: (ids: string, procedure: string, species: string) => request("GET", `/prices/compare?ids=${ids}&procedure=${encodeURIComponent(procedure)}&species=${encodeURIComponent(species)}`) };
export const pets = { list: () => request("GET", "/pets/"), create: (data: Record<string, unknown>) => request("POST", "/pets/", data), delete: (id: string) => request("DELETE", `/pets/${id}`) };
export const disputes = { list: () => request("GET", "/disputes/"), create: (data: Record<string, unknown>) => request("POST", "/disputes/", data), get: (id: string) => request("GET", `/disputes/${id}`) };
export const dashboard = { get: () => request("GET", "/dashboard/") };
