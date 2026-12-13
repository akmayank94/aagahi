import type { Metadata } from "next";

import { AboutView } from "@/components/views/AboutView";

export const metadata: Metadata = { title: "How it works" };

export default function AboutPage() {
  return <AboutView />;
}
