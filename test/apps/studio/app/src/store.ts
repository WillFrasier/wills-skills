import { seed } from "./seed.ts";

export type Role = "member" | "instructor" | "admin";

export type User = {
  id: number;
  name: string;
  email: string;
  role: Role;
  bio?: string;
  notes?: string;
  joinedOn: string;
};

export type ClassType = {
  id: number;
  name: string;
  durationMin: number;
  description: string;
  level: "all" | "beginner" | "intermediate";
};

export type ClassSession = {
  id: number;
  typeId: number;
  instructorId: number;
  startsAt: string;
  room: string;
  capacity: number;
  cancelled: boolean;
};

export type BookingStatus = "booked" | "cancelled" | "attended" | "no_show";

export type Booking = {
  id: number;
  sessionId: number;
  userId: number;
  status: BookingStatus;
  creditId: number | null;
  createdAt: string;
};

export type WaitlistEntry = {
  id: number;
  sessionId: number;
  userId: number;
  createdAt: string;
};

export type Pack = {
  id: number;
  name: string;
  credits: number;
  price: number;
  validDays: number;
  introOnly: boolean;
};

export type Credit = {
  id: number;
  userId: number;
  packId: number;
  total: number;
  remaining: number;
  pricePaid: number;
  purchasedOn: string;
  expiresOn: string;
};

export type Tables = {
  users: User[];
  classTypes: ClassType[];
  sessions: ClassSession[];
  bookings: Booking[];
  waitlist: WaitlistEntry[];
  packs: Pack[];
  credits: Credit[];
};

let tables: Tables = seed();

export function db(): Tables {
  return tables;
}

/** Throws away every change and loads the seed data again. */
export function resetStore(): void {
  tables = seed();
}

export function nextId(rows: { id: number }[]): number {
  return rows.reduce((max, r) => Math.max(max, r.id), 0) + 1;
}
