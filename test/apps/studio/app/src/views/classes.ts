import { formatDateTime } from "../clock.ts";
import type { SessionWithType } from "../repos/classes.ts";
import type { Availability } from "../services/booking.ts";
import type { Booking, User } from "../store.ts";
import { html, type SafeHtml } from "./html.ts";
import { levelLabel, plural } from "./format.ts";
import { layout } from "./layout.ts";

export type ClassPageState = {
  session: SessionWithType;
  instructor: User | undefined;
  avail: Availability;
  myBooking: Booking | undefined;
  waitPosition: number;
  credits: number | null;
};

function actions(st: ClassPageState, user: User | null): SafeHtml {
  const id = st.session.id;
  if (!user) return html`<p><a href="/login?as=1">Sign in</a> to book.</p>`;
  if (st.myBooking) {
    return html`<p class="ok">You're booked in.</p>
<form method="post" action="/bookings/${st.myBooking.id}/cancel"><button class="secondary">Cancel my booking</button></form>`;
  }
  if (!st.avail.bookable) return html`<p class="muted">${st.avail.reason ?? ""}</p>`;
  if (st.waitPosition > 0) {
    return html`<p>You're number ${st.waitPosition} on the waitlist.</p>
<form method="post" action="/classes/${id}/waitlist/leave"><button class="secondary">Leave the waitlist</button></form>`;
  }
  if (st.avail.full) {
    return html`<form method="post" action="/classes/${id}/waitlist"><button>Join the waitlist</button></form>`;
  }
  if (st.credits === 0) return html`<p>You're out of credits. <a href="/packs">Buy a pack</a> to book.</p>`;
  return html`<form method="post" action="/classes/${id}/book"><button>Book (1 credit)</button></form>`;
}

export function renderClass(st: ClassPageState, user: User | null, flash: string | null): string {
  const s = st.session;
  return layout({
    title: s.type.name,
    user,
    flash,
    body: html`<article class="class-detail">
<h1>${s.type.name}</h1>
${s.cancelled ? html`<p class="tag cancelled">Cancelled</p>` : ""}
<p class="when">${formatDateTime(s.startsAt)} &middot; ${s.type.durationMin} min &middot; ${s.room}</p>
<p>${s.type.description}</p>
<dl class="facts">
<dt>Instructor</dt><dd>${st.instructor ? html`<a href="/instructors/${st.instructor.id}">${st.instructor.name}</a>` : "TBC"}</dd>
<dt>Level</dt><dd>${levelLabel(s.type.level)}</dd>
<dt>Spots</dt><dd>${st.avail.left} of ${s.capacity} left${st.avail.waiting ? html` &middot; ${plural(st.avail.waiting, "person", "people")} waiting` : ""}</dd>
</dl>
${actions(st, user)}
</article>`,
  });
}

export function renderInstructor(instructor: User, upcoming: SessionWithType[], user: User | null): string {
  return layout({
    title: instructor.name,
    user,
    body: html`<h1>${instructor.name}</h1>
<p class="bio">${instructor.bio ?? ""}</p>
<h2>Upcoming classes</h2>
${upcoming.length ? html`<ul>${upcoming.map((s) => html`<li><a href="/classes/${s.id}">${s.type.name}</a>, ${formatDateTime(s.startsAt)}</li>`)}</ul>` : html`<p class="empty">Nothing scheduled.</p>`}`,
  });
}
