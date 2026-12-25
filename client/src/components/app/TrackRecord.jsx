import { useEffect, useState } from "react";
import { getTrackRecord } from "../../api/tasks.js";
import { safeMap } from "../../utils/safe";

// SELF_TRUST_CALIBRATION_SPEC §5 (decided 2026-12-24): how estimates compared with timed work. Your record and the
// agent's, never merged; a sentence each, nothing said below 10 tasks. A mirror, never a score.

const BOX = { marginTop: 16, padding: "12px 14px", border: "1px solid #27272a", borderRadius: 10, background: "#111113" };
const LINE = { fontSize: 12, color: "#a1a1aa", margin: "4px 0 0" };

function unwrap(response) {
  return response?.data && response?.person === undefined ? response.data : response;
}

export default function TrackRecord() {
  const [record, setRecord] = useState(null);

  useEffect(() => {
    let live = true;
    getTrackRecord().then((r) => live && setRecord(unwrap(r)), () => live && setRecord(null));
    return () => {
      live = false;
    };
  }, []);

  if (!record?.person) return null;
  const lines = [record.person.sentence, record.agent?.pairs > 0 ? record.agent.sentence : null, record.closer?.sentence]
    .filter(Boolean);
  return (
    <section style={BOX} data-testid="track-record">
      <div style={{ fontSize: 12, fontWeight: 800, color: "#e4e4e7" }}>Track record</div>
      {safeMap(lines, (line) => <p key={line} style={LINE}>{line}</p>)}
    </section>
  );
}
