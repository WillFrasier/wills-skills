import type { Role } from "./store.ts";
import type { Ctx } from "./http.ts";

export type Method = "GET" | "POST";

export type Route = {
  method: Method;
  path: string;
  /** Who may use the route. Omit for public pages; [] means any signed-in user. */
  roles?: Role[];
  handler: (ctx: Ctx) => Promise<void> | void;
};

type Compiled = Route & { regex: RegExp; keys: string[] };

export type Match = { route: Route; params: Record<string, string> };

export class Router {
  private routes: Compiled[] = [];

  add(...routes: Route[]): this {
    for (const r of routes) {
      const keys: string[] = [];
      const pattern = r.path.replace(/:(\w+)/g, (_, key: string) => {
        keys.push(key);
        return "([^/]+)";
      });
      this.routes.push({ ...r, regex: new RegExp(`^${pattern}/?$`), keys });
    }
    return this;
  }

  match(method: string, pathname: string): Match | null {
    for (const r of this.routes) {
      if (r.method !== method) continue;
      const m = r.regex.exec(pathname);
      if (!m) continue;
      const params: Record<string, string> = {};
      r.keys.forEach((k, i) => (params[k] = decodeURIComponent(m[i + 1])));
      return { route: r, params };
    }
    return null;
  }

  /** True if some route has this path under another method (for 405s). */
  hasPath(pathname: string): boolean {
    return this.routes.some((r) => r.regex.test(pathname));
  }
}
