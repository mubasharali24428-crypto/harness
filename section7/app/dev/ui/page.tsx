// /dev/ui — E1 living reference for the design system. Dev builds only: a
// production build renders the 404 page (pinned by tests/unit/devUiRoute.test.tsx),
// so nothing here can reach a customer. Sample labels on this page are
// specimens of the primitives, not product data.
import { notFound } from "next/navigation";
import { DevUiGallery } from "./DevUiGallery";

// No title in production: the 404 page must not announce the gallery.
export function generateMetadata() {
  if (process.env.NODE_ENV === "production") return {};
  return { title: "Design system — Harness", robots: { index: false, follow: false } };
}

export default function DevUiPage() {
  if (process.env.NODE_ENV === "production") notFound();
  return <DevUiGallery />;
}
