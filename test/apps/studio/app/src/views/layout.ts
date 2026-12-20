import type { User } from "../store.ts";
import { html, type Fragment, type SafeHtml } from "./html.ts";

export type Page = {
  title: string;
  user: User | null;
  flash?: string | null;
  body: Fragment;
};

function navLinks(user: User | null): SafeHtml {
  const links: SafeHtml[] = [html`<a href="/schedule">Schedule</a>`, html`<a href="/packs">Pricing</a>`];
  if (!user) {
    links.push(html`<a href="/login?as=1">Sign in</a>`);
    return html`${links}`;
  }
  links.push(html`<a href="/account">My account</a>`);
  if (user.role === "instructor" || user.role === "admin") links.push(html`<a href="/teach">Teaching</a>`);
  if (user.role === "admin") links.push(html`<a href="/admin">Admin</a>`);
  links.push(html`<form class="inline" method="post" action="/logout"><button class="link">Sign out</button></form>`);
  return html`${links}`;
}

export function layout(page: Page): string {
  return html`<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${page.title} | Studio</title>
<link rel="stylesheet" href="/static/studio.css">
</head>
<body>
<header class="top">
<a class="logo" href="/">Studio</a>
<nav aria-label="Main">${navLinks(page.user)}</nav>
</header>
<main>
${page.flash ? html`<p class="flash" role="status">${page.flash}</p>` : ""}
${page.body}
</main>
<footer class="bottom">Studio &middot; 14 Fernhill Lane &middot; Open 6:00&ndash;21:00</footer>
</body>
</html>`.value;
}

export function messagePage(title: string, message: string, user: User | null): string {
  return layout({ title, user, body: html`<h1>${title}</h1><p>${message}</p><p><a href="/schedule">Back to the schedule</a></p>` });
}
