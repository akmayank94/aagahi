import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { StationView } from "@/components/views/StationView";
import { shortName } from "@/lib/data";
import stations from "@/lib/generated/stations.json";

// One static page per configured station (D-033). The list comes from configs/delhi-ncr.yaml at build time;
// the live numbers are loaded by the browser.
export const dynamicParams = false;

export function generateStaticParams() {
  return stations.map((s) => ({ id: s.id }));
}

type Props = { params: Promise<{ id: string }> };

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params;
  const s = stations.find((x) => x.id === id);
  return { title: s ? shortName(s.name) : "Station" };
}

export default async function StationPage({ params }: Props) {
  const { id } = await params;
  const s = stations.find((x) => x.id === id);
  if (!s) notFound();
  return <StationView id={s.id} name={s.name} />;
}
