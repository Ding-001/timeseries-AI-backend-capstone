import "@testing-library/jest-dom";

// Polyfill for Vite env in tests
if (!import.meta || !("env" in import.meta)) {
  // eslint-disable-next-line no-undef
  globalThis.import = {
    meta: { env: { VITE_API_URL: "http://localhost:8000/api/v1" } },
  };
}

Object.defineProperty(window, "scrollTo", {
  value: () => {},
  writable: true,
});

// Make window.location.href assignable in tests to avoid navigation errors
try {
  Object.defineProperty(window, "location", {
    value: {
      get href() {
        return "http://localhost/";
      },
      set href(_val) {
        // no-op during tests
      },
      assign: () => {},
      replace: () => {},
    },
    writable: true,
  });
} catch {}

const originalError = console.error;
console.error = (...args) => {
  const msg = String(args[0] ?? "");
  if (
    msg.includes("ReactDOMTestUtils.act") ||
    msg.includes("Not implemented: navigation") ||
    msg.includes("useLayoutEffect does nothing on the server")
  ) {
    return;
  }
  originalError(...args);
};
