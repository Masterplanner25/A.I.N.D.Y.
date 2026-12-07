import { describe, expect, it } from "vitest";

import { MAX_PASSWORD_BYTES, newPasswordProblem, passwordBytes } from "../lib/password.js";

// Runtime 2.44.0 (DEC-147) refuses a NEW password over 72 UTF-8 bytes with a 400. The limit is bytes.
describe("newPasswordProblem", () => {
  it("accepts a password between the minimum and 72 bytes", () => {
    expect(newPasswordProblem("a".repeat(8))).toBeNull();
    expect(newPasswordProblem("a".repeat(MAX_PASSWORD_BYTES))).toBeNull();
  });

  it("refuses one shorter than the minimum", () => {
    expect(newPasswordProblem("short")).toMatch(/at least 8 characters/);
  });

  it("refuses 73 ASCII bytes", () => {
    expect(newPasswordProblem("a".repeat(MAX_PASSWORD_BYTES + 1))).toMatch(/at most 72 bytes/);
  });

  it("counts bytes, not characters", () => {
    const cjk = "密".repeat(25); // 25 characters, 75 bytes: the runtime's own example
    expect(cjk.length).toBe(25);
    expect(passwordBytes(cjk)).toBe(75);
    expect(newPasswordProblem(cjk)).toMatch(/too long/);
  });

  it("uses the caller's label", () => {
    expect(newPasswordProblem("x", { label: "Your new password" })).toMatch(/^Your new password /);
  });
});
