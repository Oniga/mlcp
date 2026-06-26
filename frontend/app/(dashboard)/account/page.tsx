import AuthForms from "@/components/AuthForms";
import LogoutButton from "@/components/LogoutButton";
import MySourcesPanel from "@/components/MySourcesPanel";
import { fetchMe, fetchMySources } from "@/lib/api";
import { getGuestTokenIfExists } from "@/lib/guestSession";

export default async function AccountPage() {
  const token = await getGuestTokenIfExists();
  const me = token ? await fetchMe(token).catch(() => null) : null;
  const sources = token ? await fetchMySources(token).catch(() => []) : [];

  return (
    <div className="flex flex-col gap-6">
      {me && !me.is_guest ? (
        <div className="flex items-center justify-between rounded-lg border border-indigo-100 bg-white p-4">
          <div>
            <p className="text-sm font-semibold text-zinc-900">Conectat ca {me.email}</p>
            <p className="text-sm text-zinc-500">{me.display_name}</p>
          </div>
          <LogoutButton />
        </div>
      ) : (
        <div className="flex flex-col gap-2">
          {me?.is_guest && (
            <p className="text-sm text-zinc-500">
              Ești pe o sesiune de oaspete. Creează un cont ca să nu pierzi accesul la favorite și știri salvate.
            </p>
          )}
          <AuthForms />
        </div>
      )}

      <MySourcesPanel sources={sources} />
    </div>
  );
}
