import { addDays, formatDay, formatTime } from "../clock.ts";
import type { SessionWithType } from "../repos/classes.ts";
import type { Availability } from "../services/booking.ts";
import type { User } from "../store.ts";
import { html, type SafeHtml } from "./html.ts";
import { layout } from "./layout.ts";

export type ScheduleRow = { session: SessionWithType; avail: Availability; instructor: string; mine: boolean };

function spotsLabel(row: ScheduleRow): SafeHtml {
  if (row.session.cancelled) return html`<span class="tag cancelled">Cancelled</span>`;
  if (row.mine) return html`<span class="tag booked">Booked</span>`;
  if (row.avail.full) return html`<span class="tag full">Full${row.avail.waiting ? ` (${row.avail.waiting} waiting)` : ""}</span>`;
  if (row.avail.left <= 3) return html`<span class="tag low">${row.avail.left} left</span>`;
  return html`<span class="tag">${row.avail.left} spots</span>`;
}

function classRow(row: ScheduleRow): SafeHtml {
  const s = row.session;
  return html`<li class="class-row${s.cancelled ? " is-cancelled" : ""}">
<time datetime="${s.startsAt}">${formatTime(s.startsAt)}</time>
<div><a href="/classes/${s.id}">${s.type.name}</a>
<span class="meta">${s.type.durationMin} min &middot; ${s.room} &middot; ${row.instructor}</span></div>
${spotsLabel(row)}
</li>`;
}

function dayBlocks(start: string, rows: ScheduleRow[]): SafeHtml[] {
  const blocks: SafeHtml[] = [];
  for (let i = 0; i < 7; i++) {
    const day = addDays(start, i);
    const todays = rows.filter((r) => r.session.startsAt.startsWith(day));
    blocks.push(html`<section class="day">
<h2>${formatDay(day)}</h2>
${todays.length ? html`<ul class="classes">${todays.map(classRow)}</ul>` : html`<p class="empty">No classes.</p>`}
</section>`);
  }
  return blocks;
}

export function renderSchedule(weekOf: string, rows: ScheduleRow[], user: User | null, flash: string | null): string {
  return layout({
    title: "Schedule",
    user,
    flash,
    body: html`<h1>Week of ${formatDay(weekOf)}</h1>
<nav class="week-nav" aria-label="Weeks">
<a href="/schedule?week=${addDays(weekOf, -7)}">&larr; Previous week</a>
<a href="/schedule?week=${addDays(weekOf, 7)}">Next week &rarr;</a>
</nav>
${dayBlocks(weekOf, rows)}`,
  });
}

export function renderHome(day: string, rows: ScheduleRow[], user: User | null, credits: number | null): string {
  const greeting = user ? html`<p class="lede">Welcome back, ${user.name.split(" ")[0]}.${credits !== null ? html` You have <strong>${credits}</strong> class ${credits === 1 ? "credit" : "credits"}.` : ""}</p>` : html`<p class="lede">Small classes, good teachers, no contracts. Buy a pack and book a spot.</p>`;
  return layout({
    title: "Home",
    user,
    body: html`<section class="hero">
<h1>Move well at Studio</h1>
${greeting}
<p><a class="button" href="/schedule">See the full schedule</a></p>
</section>
<h2>Today, ${formatDay(day)}</h2>
${rows.length ? html`<ul class="classes">${rows.map(classRow)}</ul>` : html`<p class="empty">No more classes today.</p>`}`,
  });
}
