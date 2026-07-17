import { endpoints } from "@/lib/api/endpoints";
import { http } from "@/lib/api/client";
import type { Mode } from "@/lib/types/api";

export async function getModes() {
  const summaries = await http.get<Mode[]>(endpoints.modes);

  return Promise.all(
    summaries.map(async (summary) => {
      try {
        return {
          ...summary,
          ...(await getMode(summary.key))
        };
      } catch {
        return summary;
      }
    })
  );
}

export function getMode(modeKey: string) {
  return http.get<Mode>(endpoints.mode(modeKey));
}
