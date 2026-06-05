import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";

// Mock i18next
vi.mock("react-i18next", () => ({
  useTranslation: () => ({
    t: (key: string, params?: Record<string, string | number>) => {
      if (!params) return key;
      return key.replace(/\{\{(\w+)\}\}/g, (_, k) => String(params[k] ?? ""));
    },
    i18n: { language: "zh-CN" },
  }),
}));

vi.mock("../hooks/useCurrency", () => ({
  useCurrency: () => ({ format: (v: number) => (v != null ? `¥${v.toFixed(2)}` : "—"), currency: "CNY" }),
}));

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

// ============================================================
// Login page tests
// ============================================================
import Login from "../pages/Login";

describe("Login page", () => {
  it("renders login form", () => {
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    expect(screen.getByPlaceholderText("auth.phone")).toBeTruthy();
    expect(screen.getByPlaceholderText("auth.password")).toBeTruthy();
    expect(screen.getByText("PetTrust")).toBeTruthy();
  });

  it("shows error on empty phone", async () => {
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    fireEvent.click(screen.getByRole("button", { name: "auth.login" }));
    await waitFor(() => {
      expect(screen.getByText("auth.phoneRequired")).toBeTruthy();
    });
  });

  it("toggles register mode", () => {
    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );
    fireEvent.click(screen.getByText("auth.register"));
    expect(screen.getByRole("button", { name: "auth.register" })).toBeTruthy();
  });

  it("calls login API on valid submit", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce({
      ok: true,
      json: () => Promise.resolve({ access_token: "fake-token" }),
    } as Response);

    render(
      <MemoryRouter>
        <Login />
      </MemoryRouter>
    );

    fireEvent.change(screen.getByPlaceholderText("auth.phone"), { target: { value: "13800138000" } });
    fireEvent.change(screen.getByPlaceholderText("auth.password"), { target: { value: "pass1234" } });
    fireEvent.click(screen.getByRole("button", { name: "auth.login" }));

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalled();
    });
  });
});

// ============================================================
// ErrorBoundary tests
// ============================================================
import ErrorBoundary from "../components/ErrorBoundary";

function CrashComponent({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) throw new Error("test crash");
  return <div>OK</div>;
}

describe("ErrorBoundary", () => {
  it("renders children when no error", () => {
    render(
      <MemoryRouter>
        <ErrorBoundary>
          <div data-testid="child">Works</div>
        </ErrorBoundary>
      </MemoryRouter>
    );
    expect(screen.getByTestId("child")).toBeTruthy();
  });

  it("shows fallback on error", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    render(
      <MemoryRouter>
        <ErrorBoundary>
          <CrashComponent shouldThrow={true} />
        </ErrorBoundary>
      </MemoryRouter>
    );
    expect(screen.getByText("errorBoundary.title")).toBeTruthy();
    vi.restoreAllMocks();
  });
});

// ============================================================
// NotFound page tests
// ============================================================
import NotFound from "../pages/NotFound";

describe("NotFound page", () => {
  it("renders 404", () => {
    render(
      <MemoryRouter>
        <NotFound />
      </MemoryRouter>
    );
    expect(screen.getByText("404")).toBeTruthy();
  });
});
