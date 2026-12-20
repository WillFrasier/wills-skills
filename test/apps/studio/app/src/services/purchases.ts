import { today } from "../clock.ts";
import { creditsFor, findPack, grantPack } from "../repos/packs.ts";
import type { Credit } from "../store.ts";
import { fail, ok, type Result } from "./result.ts";

/** Members who joined in the last 30 days get 10% off their first regular pack. */
export const NEW_MEMBER_DISCOUNT = 0.1;
const NEW_MEMBER_DAYS = 30;

export function priceFor(userId: number, joinedOn: string, packId: number): number | undefined {
  const pack = findPack(packId);
  if (!pack) return undefined;
  if (pack.introOnly) return pack.price;
  const daysSinceJoin = (Date.parse(today()) - Date.parse(joinedOn)) / 86_400_000;
  const firstRegular = !creditsFor(userId).some((c) => !findPack(c.packId)?.introOnly);
  if (daysSinceJoin <= NEW_MEMBER_DAYS && firstRegular) return pack.price * (1 - NEW_MEMBER_DISCOUNT);
  return pack.price;
}

export function perClass(price: number, credits: number): number {
  return price / credits;
}

export function buyPack(user: { id: number; joinedOn: string }, packId: number): Result<Credit> {
  const pack = findPack(packId);
  if (!pack) return fail("That pack doesn't exist.");
  if (pack.introOnly && creditsFor(user.id).some((c) => c.packId === pack.id)) {
    return fail("You've already used your intro week.");
  }
  const price = priceFor(user.id, user.joinedOn, packId) ?? pack.price;
  // Payment is out of scope for the demo: the card is always accepted.
  return ok(grantPack(user.id, pack, today(), price));
}
