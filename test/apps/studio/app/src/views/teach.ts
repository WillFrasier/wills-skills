import { formatDateTime } from "../clock.ts";
import type { SessionWithType } from "../repos/classes.ts";
import type { Booking, User } from "../store.ts";
import { html, raw } from "./html.ts";
import { layout } from "./layout.ts";

export type TeachRow = { session: SessionWithType; booked: number; waiting: number };

function table(rows: TeachRow[]) {
  return html`<table><thead><tr><th>Class</th><th>When</th><th>Room</th><th>Booked</th><th>Waiting</th></tr></thead><tbody>
${rows.map(
  (r) => html`<tr class="${r.session.cancelled ? "is-cancelled" : ""}">
<td><a href="/teach/classes/${r.session.id}">${r.session.type.name}</a></td>
<td>${formatDateTime(r.session.startsAt)}</td>
<td>${r.session.room}</td>
<td>${r.booked} / ${r.session.capacity}</td>
<td>${r.waiting}</td>
</tr>`,
)}
</tbody></table>`;
}

export function renderTeachHome(upcoming: TeachRow[], recent: TeachRow[], user: User, flash: string | null): string {
  return layout({
    title: "Teaching",
    user,
    flash,
    body: html`<h1>Your classes</h1>
<h2>Coming up</h2>
${upcoming.length ? table(upcoming) : html`<p class="empty">Nothing scheduled.</p>`}
<h2>Recent</h2>
${recent.length ? table(recent) : html`<p class="empty">No recent classes.</p>`}`,
  });
}

export type RosterLine = { booking: Booking; member: User | undefined };

export function renderRoster(session: SessionWithType, lines: RosterLine[], waiting: (User | undefined)[], canMark: boolean, user: User, flash: string | null): string {
  const rows = lines.map(({ booking, member }) => {
    const notes = member?.notes ? raw(member.notes.replace(/\n/g, "<br>")) : "";
    const checked = booking.status === "attended" ? " checked" : "";
    return html`<tr>
<td>${canMark ? html`<input type="checkbox" name="present" value="${booking.userId}" id="p${booking.userId}"${raw(checked)}>` : ""}</td>
<td><label for="p${booking.userId}">${member?.name ?? "Unknown member"}</label></td>
<td class="notes">${notes}</td>
<td>${booking.status === "booked" ? "" : booking.status.replace("_", " ")}</td>
</tr>`;
  });
  return layout({
    title: `Roster: ${session.type.name}`,
    user,
    flash,
    body: html`<h1>${session.type.name}</h1>
<p class="when">${formatDateTime(session.startsAt)} &middot; ${session.room} &middot; ${lines.length} of ${session.capacity} booked</p>
${lines.length
  ? html`<form method="post" action="/teach/classes/${session.id}/attendance">
<table><thead><tr><th><span class="sr-only">Present</span></th><th>Member</th><th>Notes</th><th>Status</th></tr></thead>
<tbody>${rows}</tbody></table>
${canMark ? html`<button>Save attendance</button>` : html`<p class="muted">Attendance opens when the class starts.</p>`}
</form>`
  : html`<p class="empty">No one has booked yet.</p>`}
${waiting.length ? html`<h2>Waitlist</h2><ol>${waiting.map((w) => html`<li>${w?.name ?? "Unknown member"}</li>`)}</ol>` : ""}`,
  });
}
