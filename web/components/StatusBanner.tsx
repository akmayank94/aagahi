import { fmtDateTime, getStatus } from "@/lib/data";

// Shown when data is late or a source failed (M7, D-026). Observations normally arrive ~3 h late (T-13),
// so the banner appears only when the newest observation is more than 5 h old or the run is not "ok".
const LATE_MIN = 300;

export async function StatusBanner() {
  const st = await getStatus();
  if (!st) {
    return (
      <div role="status" className="bg-[#FFF4D6] px-4 py-2 text-center text-sm text-[#5A4300]">
        Live data could not be loaded right now. Please try again in a few minutes.
      </div>
    );
  }
  const issuedAgeMin = (Date.now() - new Date(st.issued_at).getTime()) / 60000;
  const late = (st.observations.age_minutes ?? Infinity) > LATE_MIN || issuedAgeMin > 180;
  if (st.state === "ok" && !late) return null;
  return (
    <div role="status" className="bg-[#FFF4D6] px-4 py-2 text-center text-sm text-[#5A4300]">
      Data delayed: latest station reading {fmtDateTime(st.observations.latest_time_utc)} IST, forecast issued{" "}
      {fmtDateTime(st.issued_at)} IST. {st.state !== "ok" ? "Some sources failed this hour." : ""}
    </div>
  );
}
