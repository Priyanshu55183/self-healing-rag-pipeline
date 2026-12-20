export default function PagePlaceholder({
  icon,
  title,
  description,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
}) {
  return (
    <div className="glass-card mx-auto flex max-w-xl flex-col items-center justify-center px-6 py-16 text-center">
      {icon}
      <p className="mt-3 text-sm font-semibold text-slate-400">{title}</p>
      <p className="mt-1 max-w-sm text-xs leading-relaxed text-slate-600">
        {description}
      </p>
    </div>
  );
}
