import { db, nextId, type Credit, type Pack } from "../store.ts";
import { addDays } from "../clock.ts";

export function listPacks(): Pack[] {
  return db().packs;
}

export function findPack(id: number): Pack | undefined {
  return db().packs.find((p) => p.id === id);
}

export function creditsFor(userId: number): Credit[] {
  return db()
    .credits.filter((c) => c.userId === userId)
    .sort((a, b) => a.purchasedOn.localeCompare(b.purchasedOn));
}

/** Credits a member can still spend on `day`. */
export function usableCredits(userId: number, day: string): Credit[] {
  return creditsFor(userId)
    .filter((c) => c.remaining > 0 && c.expiresOn >= day)
    .sort((a, b) => a.expiresOn.localeCompare(b.expiresOn));
}

export function balance(userId: number, day: string): number {
  return usableCredits(userId, day).reduce((sum, c) => sum + c.remaining, 0);
}

/** Spends one credit, soonest-expiring first. Returns the credit used, or null if there is none. */
export function spendCredit(userId: number, day: string): Credit | null {
  const credit = usableCredits(userId, day)[0];
  if (!credit) return null;
  credit.remaining -= 1;
  return credit;
}

/** Puts a credit back. Returns false if there was nothing to refund or its pack has expired. */
export function refundCredit(creditId: number | null, day: string): boolean {
  if (creditId == null) return false;
  const credit = db().credits.find((c) => c.id === creditId);
  if (!credit || credit.expiresOn < day || credit.remaining >= credit.total) return false;
  credit.remaining += 1;
  return true;
}

export function grantPack(userId: number, pack: Pack, day: string, pricePaid: number): Credit {
  const rows = db().credits;
  const row: Credit = {
    id: nextId(rows),
    userId,
    packId: pack.id,
    total: pack.credits,
    remaining: pack.credits,
    pricePaid,
    purchasedOn: day,
    expiresOn: addDays(day, pack.validDays),
  };
  rows.push(row);
  return row;
}

export function allCredits(): Credit[] {
  return db().credits;
}
