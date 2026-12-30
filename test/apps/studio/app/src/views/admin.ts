import { formatDateTime } from "../clock.ts";
import type { SessionWithType } from "../repos/classes.ts";
import type { ClassType, User } from "../store.ts";
import { html } from "./html.ts";
import { money } from "./format.ts";
import { layout } from "./layout.ts";

export type AdminStats = {
  members: number;
  bookingsThisWeek: number;
  revenueThisMonth: number;
  fillRate: number;
};

export type AdminRow = { session: SessionWithType; booked: number; waiting: number };

export function renderAdmin(stats: AdminStats, rows: AdminRow[], members: { user: User; credits: number }[], user: User, flash: string | null): string {
  return layout({
    title: "Admin",
    user,
    flash,
    body: html`<h1>Studio admin</h1>
<ul class="stats">
<li><strong>${stats.members}</strong> members</li>
<li><strong>${stats.bookingsThisWeek}</strong> bookings this week</li>
<li><strong>${money(stats.revenueThisMonth)}</strong> pack sales this month</li>
<li><strong>${Math.round(stats.fillRate * 100)}%</strong> of spots filled</li>
</ul>
<p><a class="button" href="/admin/classes/new">Add a class</a></p>
<h2>This week and next</h2>
<table><thead><tr><th>Class</th><th>When</th><th>Booked</th><th>Waiting</th><th></th></tr></thead><tbody>
${rows.map(
  (r) => html`<tr class="${r.session.cancelled ? "is-cancelled" : ""}">
<td><a href="/teach/classes/${r.session.id}">${r.session.type.name}</a></td>
<td>${formatDateTime(r.session.startsAt)}</td>
<td>${r.booked} / ${r.session.capacity}</td>
<td>${r.waiting}</td>
<td>${r.session.cancelled
    ? "Cancelled"
    : html`<form class="inline" method="post" action="/admin/classes/${r.session.id}/cancel"><button class="link danger">Cancel class</button></form>`}</td>
</tr>`,
)}
</tbody></table>
<h2>Members</h2>
<table><thead><tr><th>Name</th><th>Email</th><th>Credits</th></tr></thead><tbody>
${members.map((m) => html`<tr><td>${m.user.name}</td><td>${m.user.email}</td><td>${m.credits}</td></tr>`)}
</tbody></table>`,
  });
}

export type NewClassForm = { typeId: string; instructorId: string; date: string; time: string; room: string; capacity: string };

export function renderNewClass(types: ClassType[], instructors: User[], form: NewClassForm, user: User, error = ""): string {
  return layout({
    title: "Add a class",
    user,
    body: html`<h1>Add a class</h1>
${error ? html`<p class="error" role="alert">${error}</p>` : ""}
<form class="stack" method="post" action="/admin/classes">
<label for="typeId">Class</label>
<select id="typeId" name="typeId">${types.map((t) => html`<option value="${t.id}"${String(t.id) === form.typeId ? " selected" : ""}>${t.name} (${t.durationMin} min)</option>`)}</select>
<label for="instructorId">Instructor</label>
<select id="instructorId" name="instructorId">${instructors.map((i) => html`<option value="${i.id}"${String(i.id) === form.instructorId ? " selected" : ""}>${i.name}</option>`)}</select>
<label for="date">Date</label>
<input id="date" name="date" type="date" value="${form.date}" required>
<label for="time">Start time (UTC)</label>
<input id="time" name="time" type="time" value="${form.time}" required>
<label for="room">Room</label>
<input id="room" name="room" value="${form.room}" required>
<label for="capacity">Capacity</label>
<input id="capacity" name="capacity" type="number" value="${form.capacity}">
<button>Add class</button>
</form>`,
  });
}
