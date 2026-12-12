import { cn } from "@/lib/utils";

type BadgeVariant = "success" | "warning" | "danger" | "info" | "default";

const styles: Record<BadgeVariant, string> = {
  success: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
  warning: "bg-amber-500/15 text-amber-400 border-amber-500/30",
  danger:  "bg-red-500/15 text-red-400 border-red-500/30",
  info:    "bg-indigo-500/15 text-indigo-400 border-indigo-500/30",
  default: "bg-gray-700/50 text-gray-400 border-gray-600/30",
};

export function Badge({
  variant = "default", children, className,
}: { variant?: BadgeVariant; children: React.ReactNode; className?: string }) {
  return (
    <span className={cn(
      "inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold border",
      styles[variant], className
    )}>
      {children}
    </span>
  );
}
