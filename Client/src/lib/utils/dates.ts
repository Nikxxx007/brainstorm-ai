import { formatDistanceToNowStrict, parseISO } from "date-fns";

export function formatDateTime(value?: string | null) {
  if (!value) {
    return "Not available";
  }

  try {
    return parseISO(value).toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  } catch {
    return value;
  }
}

export function formatRelativeTime(value?: string | null) {
  if (!value) {
    return "Not available";
  }

  try {
    return `${formatDistanceToNowStrict(parseISO(value))} ago`;
  } catch {
    return value;
  }
}
