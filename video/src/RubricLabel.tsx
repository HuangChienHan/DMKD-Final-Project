import rubric from "./config/rubric.json";

const labels = new Map<string, string>(Object.entries(rubric.slides));
for (const group of rubric.demo) {
  for (const id of group.shots) labels.set(id, group.label);
}

export function RubricLabel({
  id,
  team = false,
}: {
  id: string;
  team?: boolean;
}) {
  const label = team ? rubric.team : labels.get(id);
  if (!label) throw new Error("Missing rubric label for " + id);
  return <span className="rubric-label">{label}</span>;
}
