import { Badge } from "@/components/ui";
import type { BookingStatus } from "@/lib/data";

const LABELS: Record<BookingStatus, [string, "green" | "amber" | "gray" | "red" | "blue"]> = {
  requested: ["Așteaptă confirmarea", "amber"],
  confirmed: ["Confirmată", "green"],
  declined: ["Refuzată", "red"],
  cancelled: ["Anulată", "gray"],
  completed: ["Finalizată", "blue"],
};

export function BookingStatusBadge({ status }: { status: BookingStatus }) {
  const [text, tone] = LABELS[status];
  return <Badge tone={tone}>{text}</Badge>;
}
