// The runtime's rules for a NEW password (register, change, reset), checked here so the obvious
// failure is caught before a round trip. The server still enforces both; this is a courtesy, not the guard.
//
// - MIN_PASSWORD_LENGTH: the runtime's minimum, in characters (since 2.0.0).
// - MAX_PASSWORD_BYTES: bcrypt reads only the first 72 bytes, and since runtime 2.44.0 (DEC-147) setting a
//   longer password is a 400. The limit is UTF-8 BYTES, not characters: a non-ASCII character takes 2-4 bytes.
//   Login is unchanged, so never apply this to a sign-in field.
export const MIN_PASSWORD_LENGTH = 8;
export const MAX_PASSWORD_BYTES = 72;

export function passwordBytes(password) {
  return new TextEncoder().encode(password ?? "").length;
}

/** The sentence to show for a new password the runtime would refuse, or null if it would accept it. */
export function newPasswordProblem(password, { label = "Your password" } = {}) {
  if ((password ?? "").length < MIN_PASSWORD_LENGTH) {
    return `${label} must be at least ${MIN_PASSWORD_LENGTH} characters.`;
  }
  if (passwordBytes(password) > MAX_PASSWORD_BYTES) {
    return `${label} is too long: at most ${MAX_PASSWORD_BYTES} bytes (accented letters and symbols count as 2 to 4).`;
  }
  return null;
}
