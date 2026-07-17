import { PageHeader } from "@/components/layout/PageHeader";
import { SettingsPanel } from "@/components/layout/SettingsPanel";

export default function SettingsPage() {
  return (
    <>
      <PageHeader
        title="Settings"
        description="Check backend connectivity and confirm frontend configuration."
      />
      <SettingsPanel />
    </>
  );
}
