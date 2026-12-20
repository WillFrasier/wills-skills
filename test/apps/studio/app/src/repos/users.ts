import { db, type Role, type User } from "../store.ts";

export function findUser(id: number): User | undefined {
  return db().users.find((u) => u.id === id);
}

export function usersWithRole(role: Role): User[] {
  return db().users.filter((u) => u.role === role);
}

export function updateProfile(id: number, changes: { name?: string; notes?: string }): User | undefined {
  const user = findUser(id);
  if (!user) return undefined;
  if (changes.name !== undefined) user.name = changes.name;
  if (changes.notes !== undefined) user.notes = changes.notes;
  return user;
}
