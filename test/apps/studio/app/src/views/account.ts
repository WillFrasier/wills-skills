import { formatDateTime, formatDay } from "../clock.ts";
import type { SessionWithType } from "../repos/classes.ts";
import type { Booking, Credit, Pack, User } from "../store.ts";
import { html } from "./html.ts";
import { money } from "./format.ts";
import { layout } from "./layout.ts";

export type AccountData = {
  balance: number;
  upcoming: { booking: Booking; session: SessionWithType }[];
  past: { booking: Booking; session: SessionWithType }[];
  waiting: { session: SessionWithType; position: number }[];
  credits: { credit: Credit; pack: Pack | undefined; expired: boolean }[];
};

const STATUS_LABEL: Record<Booking["status"], string> = {
  booked: "Booked",
  cancelled: "Cancelled",
  attended: "Attended",
  no_show: "Missed",
};

export function renderAccount(user: User, data: AccountData, flash: string | null, error = ""): string {
  return layout({
    title: "My account",
    user,
    flash,
    body: html`<h1>My account</h1>
<p class="balance">Class credits: <strong>${data.balance}</strong> &middot; <a href="/packs">Buy more</a></p>

<h2>Upcoming</h2>
${data.upcoming.length
  ? html`<ul class="bookings">${data.upcoming.map(
      ({ booking, session }) => html`<li>
<a href="/classes/${session.id}">${session.type.name}</a>, ${formatDateTime(session.startsAt)}
<form class="inline" method="post" action="/bookings/${booking.id}/cancel"><button class="link">Cancel</button></form>
</li>`,
    )}</ul>`
  : html`<p class="empty">No upcoming classes. <a href="/schedule">Book one</a>.</p>`}

${data.waiting.length
  ? html`<h2>Waitlists</h2><ul>${data.waiting.map(
      (w) => html`<li><a href="/classes/${w.session.id}">${w.session.type.name}</a>, ${formatDateTime(w.session.startsAt)}: number ${w.position}</li>`,
    )}</ul>`
  : ""}

<h2>History</h2>
${data.past.length
  ? html`<table><thead><tr><th>Class</th><th>When</th><th>Status</th></tr></thead><tbody>${data.past.map(
      ({ booking, session }) => html`<tr><td>${session.type.name}</td><td>${formatDateTime(session.startsAt)}</td><td>${STATUS_LABEL[booking.status]}</td></tr>`,
    )}</tbody></table>`
  : html`<p class="empty">No past classes yet.</p>`}

<h2>Packs</h2>
${data.credits.length
  ? html`<table><thead><tr><th>Pack</th><th>Bought</th><th>Left</th><th>Expires</th><th>Paid</th></tr></thead><tbody>${data.credits.map(
      ({ credit, pack, expired }) => html`<tr class="${expired ? "expired" : ""}"><td>${pack?.name ?? "Pack"}</td><td>${formatDay(credit.purchasedOn)}</td><td>${credit.remaining} of ${credit.total}</td><td>${expired ? "Expired" : formatDay(credit.expiresOn)}</td><td>${money(credit.pricePaid)}</td></tr>`,
    )}</tbody></table>`
  : html`<p class="empty">You haven't bought a pack yet.</p>`}

<h2>Profile</h2>
${error ? html`<p class="error" role="alert">${error}</p>` : ""}
<form class="stack" method="post" action="/account">
<label for="name">Name</label>
<input id="name" name="name" value="${user.name}" required>
<label for="notes">Notes for instructors (injuries, pregnancy, anything we should know)</label>
<textarea id="notes" name="notes" rows="3">${user.notes ?? ""}</textarea>
<button>Save</button>
</form>
<p class="muted">${user.email} &middot; member since ${formatDay(user.joinedOn)}</p>`,
  });
}
