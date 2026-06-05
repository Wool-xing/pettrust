import { describe, it, expect, vi, beforeEach } from "vitest";

const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] ?? null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { store = {}; },
  };
})();
Object.defineProperty(window, "localStorage", { value: localStorageMock });

beforeEach(() => {
  localStorageMock.clear();
  vi.restoreAllMocks();
});

describe("API client", () => {
  it("auth.login calls correct endpoint and stores token", async () => {
    const spy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ access_token: "tok" }),
    } as Response);

    const { auth } = await import("../api");
    await auth.login({ phone: "13800138000", password: "pass1234" });

    expect(spy).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({ method: "POST" })
    );
    expect(localStorageMock.getItem("access_token")).toBe("tok");
    spy.mockRestore();
  });

  it("auth.logout clears token", async () => {
    localStorageMock.setItem("access_token", "old-token");
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({}),
    } as Response);

    const { auth } = await import("../api");
    await auth.logout();

    expect(localStorageMock.getItem("access_token")).toBeNull();
    vi.restoreAllMocks();
  });

  it("hospitals.list calls correct endpoint", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve([]),
    } as Response);

    const { hospitals } = await import("../api");
    await hospitals.list({ city: "北京", keyword: "瑞鹏" });

    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/hospitals/"),
      expect.any(Object)
    );
    vi.restoreAllMocks();
  });

  it("pets.list calls correct endpoint", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ items: [], total: 0 }),
    } as Response);

    const { pets } = await import("../api");
    await pets.list();

    expect(globalThis.fetch).toHaveBeenCalledWith(
      "/api/pets/",
      expect.objectContaining({ method: "GET" })
    );
    vi.restoreAllMocks();
  });

  it("disputes.create calls correct endpoint", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ id: "d1" }),
    } as Response);

    const { disputes } = await import("../api");
    await disputes.create({ hospital_id: "h1", procedure_name: "疫苗", charged_amount: 500 });

    expect(globalThis.fetch).toHaveBeenCalledWith(
      "/api/disputes/",
      expect.objectContaining({ method: "POST" })
    );
    vi.restoreAllMocks();
  });

  it("prices.search calls correct endpoint", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ items: [] }),
    } as Response);

    const { prices } = await import("../api");
    await prices.search({ city: "上海", procedure: "体检" });

    expect(globalThis.fetch).toHaveBeenCalledWith(
      expect.stringContaining("/api/prices/search?"),
      expect.any(Object)
    );
    vi.restoreAllMocks();
  });
});
