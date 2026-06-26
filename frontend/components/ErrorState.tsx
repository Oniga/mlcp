export default function ErrorState({ message }: { message?: string }) {
  return (
    <p className="rounded-md border border-red-200 bg-red-50 px-4 py-3 text-center text-sm text-red-600">
      {message ?? "Nu am putut încărca conținutul. Încearcă din nou în câteva momente."}
    </p>
  );
}
