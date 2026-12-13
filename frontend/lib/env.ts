const dev = process.env.NODE_ENV === "development";

export const isDev = dev;
/** Empty in a production build without NEXT_PUBLIC_API_URL, which hides the chat entirely. */
export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? (dev ? "http://localhost:8000" : "")).replace(/\/$/, "");
export const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";
