import { useRef } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getVersion, getWhatsNew, markWhatsNewSeen } from "../api/version";

// Ported from VideoGameTrackarr. Changes at most once per release, so a long staleTime just
// avoids refetching on every remount/focus.
//
// checkForUpdates() is for the About page's "Check for updates" button: plain refetch() would
// only bypass this hook's own staleTime, not the backend's 6-hour GitHub cache
// (version_service.py), so a manual check could replay a stale answer. forceRef makes the next
// queryFn call ask for force=true without changing the queryKey on every render.
export function useVersion() {
  const forceRef = useRef(false);
  const query = useQuery({
    queryKey: ["version"],
    queryFn: () => {
      const force = forceRef.current;
      forceRef.current = false;
      return getVersion(force);
    },
    staleTime: 60 * 60 * 1000,
  });

  const checkForUpdates = () => {
    forceRef.current = true;
    return query.refetch();
  };

  return { ...query, checkForUpdates };
}

// Asked once per app load: the answer only changes with an upgrade (which reloads the app)
// or when it's marked seen (which clears it below). Never saved to the offline
// cache: with no expiry, a browser would reuse the last "nothing new" answer after an upgrade
// instead of asking again.
export function useWhatsNew() {
  return useQuery({
    queryKey: ["whatsNew"],
    queryFn: getWhatsNew,
    staleTime: Infinity,
    retry: false,
    meta: { persist: false },
  });
}

export function useMarkWhatsNewSeen() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: markWhatsNewSeen,
    // Before the request, so the popup closes even if the server can't be reached; it then
    // shows again on the next load.
    onMutate: () => {
      queryClient.setQueryData(
        ["whatsNew"],
        (current: Awaited<ReturnType<typeof getWhatsNew>> | undefined) =>
          current ? { ...current, releases: [], notesUnavailable: false } : current
      );
    },
  });
}
