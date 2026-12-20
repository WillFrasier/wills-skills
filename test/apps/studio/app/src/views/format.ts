export function money(amount: number): string {
  return "$" + amount.toFixed(2);
}

export function plural(n: number, one: string, many = one + "s"): string {
  return `${n} ${n === 1 ? one : many}`;
}

export function levelLabel(level: "all" | "beginner" | "intermediate"): string {
  return level === "all" ? "All levels" : level[0].toUpperCase() + level.slice(1);
}
