// A tiny tagged template: values are escaped unless wrapped in raw() or produced by html``.

export class SafeHtml {
  readonly value: string;
  constructor(value: string) {
    this.value = value;
  }
  toString(): string {
    return this.value;
  }
}

export type Fragment = SafeHtml | string | number | null | undefined | false | Fragment[];

export function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function raw(s: string): SafeHtml {
  return new SafeHtml(s);
}

function stringify(f: Fragment): string {
  if (f == null || f === false) return "";
  if (Array.isArray(f)) return f.map(stringify).join("");
  if (f instanceof SafeHtml) return f.value;
  return escapeHtml(String(f));
}

export function html(strings: TemplateStringsArray, ...values: Fragment[]): SafeHtml {
  let out = strings[0];
  values.forEach((v, i) => {
    out += stringify(v) + strings[i + 1];
  });
  return new SafeHtml(out);
}
