#!/usr/bin/env node
/**
 * Generate ADMIN_PASSWORD_HASH (scrypt) and a 32-byte random SESSION_SECRET
 * for Netlify environment variables.
 *
 * Usage:
 *   node scripts/hash-password.mjs "YourStrongPassphrase!2026"
 *   (or run with no argument to enter interactively)
 */
import crypto from "node:crypto";
import readline from "node:readline/promises";

function checkStrength(pwd) {
  const issues = [];
  if (pwd.length < 12) issues.push("at least 12 characters");
  if (!/[a-z]/.test(pwd)) issues.push("a lowercase letter");
  if (!/[A-Z]/.test(pwd)) issues.push("an uppercase letter");
  if (!/[0-9]/.test(pwd)) issues.push("a number");
  if (!/[^a-zA-Z0-9]/.test(pwd)) issues.push("a symbol");
  return issues;
}

let password = process.argv[2] || "";
if (!password) {
  const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
  password = await rl.question("Enter a strong admin password (min 12 chars, upper/lower/number/symbol): ");
  rl.close();
}

const issues = checkStrength(password);
if (issues.length > 0) {
  console.error("Password is not strong enough. Please include: " + issues.join(", ") + ".");
  process.exit(1);
}

const salt = crypto.randomBytes(16);
const hash = crypto.scryptSync(password, salt, 64, { N: 16384, r: 8, p: 1 });
const adminPasswordHash = `scrypt:${salt.toString("hex")}:${hash.toString("hex")}`;
const sessionSecret = crypto.randomBytes(32).toString("hex");

console.log("\nAdd these two environment variables in Netlify (Site settings -> Environment variables):\n");
console.log(`ADMIN_PASSWORD_HASH=${adminPasswordHash}`);
console.log(`SESSION_SECRET=${sessionSecret}\n`);
console.log("Never commit these values to git or paste them into frontend files.");
