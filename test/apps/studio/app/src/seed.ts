import type { Tables } from "./store.ts";

// Demo data. Times are UTC. "Now" for the demo is Mon 9 Mar 2026, 07:30 (see clock.ts).
export function seed(): Tables {
  return {
    users: [
      { id: 1, name: "Noor Vasquez-Hale", email: "noor@example.test", role: "member", joinedOn: "2025-11-04", notes: "Left knee: avoid deep lunges." },
      { id: 2, name: "Elias Brennholt", email: "elias@example.test", role: "member", joinedOn: "2026-02-20" },
      {
        id: 3,
        name: "Marisol Teague",
        email: "marisol@example.test",
        role: "instructor",
        joinedOn: "2024-06-01",
        bio: "Teaches flow, strength and mobility. Former rowing coach; big on slow, controlled reps.",
      },
      { id: 4, name: "Desmond Achterberg", email: "desk@example.test", role: "admin", joinedOn: "2024-01-10" },
    ],
    classTypes: [
      { id: 1, name: "Morning Flow", durationMin: 60, level: "all", description: "A steady vinyasa-style flow to wake up the whole body." },
      { id: 2, name: "Spin Intervals", durationMin: 45, level: "intermediate", description: "Hill climbs and sprints on the bike. Bring water." },
      { id: 3, name: "Strength Circuit", durationMin: 50, level: "all", description: "Kettlebells, bands and bodyweight in timed stations." },
      { id: 4, name: "Mat Pilates", durationMin: 55, level: "beginner", description: "Core control and posture work on the mat." },
      { id: 5, name: "Mobility Reset", durationMin: 30, level: "all", description: "Short, slow session for hips, shoulders and spine." },
    ],
    sessions: [
      // last week
      { id: 101, typeId: 1, instructorId: 3, startsAt: "2026-03-02T07:00:00Z", room: "Room A", capacity: 12, cancelled: false },
      { id: 102, typeId: 2, instructorId: 3, startsAt: "2026-03-03T18:00:00Z", room: "Spin Room", capacity: 10, cancelled: false },
      { id: 103, typeId: 3, instructorId: 3, startsAt: "2026-03-05T12:15:00Z", room: "Room A", capacity: 12, cancelled: false },
      // this week
      { id: 201, typeId: 1, instructorId: 3, startsAt: "2026-03-09T08:00:00Z", room: "Room A", capacity: 12, cancelled: false },
      { id: 202, typeId: 5, instructorId: 3, startsAt: "2026-03-09T12:30:00Z", room: "Room B", capacity: 8, cancelled: false },
      { id: 203, typeId: 2, instructorId: 3, startsAt: "2026-03-10T18:00:00Z", room: "Spin Room", capacity: 10, cancelled: false },
      { id: 204, typeId: 4, instructorId: 3, startsAt: "2026-03-11T09:30:00Z", room: "Room B", capacity: 1, cancelled: false },
      { id: 205, typeId: 3, instructorId: 3, startsAt: "2026-03-11T18:30:00Z", room: "Room A", capacity: 12, cancelled: false },
      { id: 206, typeId: 1, instructorId: 3, startsAt: "2026-03-12T07:00:00Z", room: "Room A", capacity: 12, cancelled: false },
      { id: 207, typeId: 2, instructorId: 3, startsAt: "2026-03-13T17:30:00Z", room: "Spin Room", capacity: 10, cancelled: true },
      { id: 208, typeId: 3, instructorId: 3, startsAt: "2026-03-14T10:00:00Z", room: "Room A", capacity: 14, cancelled: false },
      { id: 209, typeId: 5, instructorId: 3, startsAt: "2026-03-15T11:00:00Z", room: "Room B", capacity: 8, cancelled: false },
      // next week
      { id: 301, typeId: 1, instructorId: 3, startsAt: "2026-03-16T07:00:00Z", room: "Room A", capacity: 12, cancelled: false },
      { id: 302, typeId: 4, instructorId: 3, startsAt: "2026-03-18T09:30:00Z", room: "Room B", capacity: 6, cancelled: false },
      { id: 303, typeId: 2, instructorId: 3, startsAt: "2026-03-19T18:00:00Z", room: "Spin Room", capacity: 10, cancelled: false },
      { id: 304, typeId: 3, instructorId: 3, startsAt: "2026-03-21T10:00:00Z", room: "Room A", capacity: 14, cancelled: false },
    ],
    bookings: [
      { id: 1, sessionId: 101, userId: 1, status: "attended", creditId: 1, createdAt: "2026-02-28T19:02:00Z" },
      { id: 2, sessionId: 103, userId: 1, status: "no_show", creditId: 1, createdAt: "2026-03-01T08:40:00Z" },
      { id: 3, sessionId: 102, userId: 2, status: "attended", creditId: 3, createdAt: "2026-02-21T10:15:00Z" },
      { id: 4, sessionId: 103, userId: 2, status: "attended", creditId: 3, createdAt: "2026-02-22T16:30:00Z" },
      { id: 5, sessionId: 204, userId: 2, status: "booked", creditId: 3, createdAt: "2026-02-25T07:55:00Z" },
      { id: 6, sessionId: 205, userId: 1, status: "booked", creditId: 1, createdAt: "2026-03-06T21:10:00Z" },
      { id: 7, sessionId: 203, userId: 1, status: "cancelled", creditId: 1, createdAt: "2026-03-04T12:00:00Z" },
    ],
    waitlist: [{ id: 1, sessionId: 204, userId: 1, createdAt: "2026-03-07T09:20:00Z" }],
    packs: [
      { id: 1, name: "Drop-in", credits: 1, price: 24.0, validDays: 30, introOnly: false },
      { id: 2, name: "Intro week", credits: 3, price: 29.99, validDays: 7, introOnly: true },
      { id: 3, name: "5-class pack", credits: 5, price: 104.5, validDays: 60, introOnly: false },
      { id: 4, name: "10-class pack", credits: 10, price: 189.9, validDays: 120, introOnly: false },
    ],
    credits: [
      { id: 1, userId: 1, packId: 4, total: 10, remaining: 7, pricePaid: 189.9, purchasedOn: "2026-01-15", expiresOn: "2026-05-15" },
      { id: 2, userId: 1, packId: 1, total: 1, remaining: 1, pricePaid: 24.0, purchasedOn: "2026-03-01", expiresOn: "2026-03-31" },
      { id: 3, userId: 2, packId: 2, total: 3, remaining: 0, pricePaid: 29.99, purchasedOn: "2026-02-20", expiresOn: "2026-02-27" },
    ],
  };
}
