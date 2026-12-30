import type { Pack, User } from "../store.ts";
import { perClass } from "../services/purchases.ts";
import { html } from "./html.ts";
import { money, plural } from "./format.ts";
import { layout } from "./layout.ts";

export type PackOffer = { pack: Pack; price: number; available: boolean };

export function renderPacks(offers: PackOffer[], user: User | null, flash: string | null): string {
  return layout({
    title: "Pricing",
    user,
    flash,
    body: html`<h1>Class packs</h1>
<p>Every class costs one credit. Packs never auto-renew.</p>
<ul class="packs">
${offers.map(({ pack, price, available }) => html`<li class="pack">
<h2>${pack.name}</h2>
<p class="price">${money(price)}${price !== pack.price ? html` <s>${money(pack.price)}</s>` : ""}</p>
<p>${plural(pack.credits, "class", "classes")} &middot; ${money(perClass(price, pack.credits))} per class</p>
<p class="muted">Use within ${pack.validDays} days${pack.introOnly ? " · one per member" : ""}</p>
${user
  ? available
    ? html`<form method="post" action="/packs/${pack.id}/buy"><button>Buy</button></form>`
    : html`<p class="muted">Already used</p>`
  : html`<p><a href="/login?as=1">Sign in to buy</a></p>`}
</li>`)}
</ul>`,
  });
}
