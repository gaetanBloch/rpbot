/**
 * Commitlint configuration — enforces Conventional Commits.
 *
 * Extends the standard @commitlint/config-conventional preset and customizes:
 * - Allowed commit types (see type-enum below)
 * - Maximum header length (100 chars — matches our Ruff line-length)
 *
 * Executed by Lefthook's commit-msg hook via `bunx commitlint --edit`.
 * See ADR-006 for rationale on Conventional Commits and Bun.
 *
 * Format: <type>(<optional scope>): <description>
 * Example: feat(chat): add streaming response support
 *
 * Docs: https://commitlint.js.org/
 */
module.exports = {
  extends: ["@commitlint/config-conventional"],
  rules: {
    "header-max-length": [2, "always", 100],
    "type-enum": [
      2,         // 2 = error (reject commit), 1 = warning, 0 = disabled
      "always",  // Always enforce this rule
      [
        "feat",      // New feature
        "fix",       // Bug fix
        "docs",      // Documentation only
        "style",     // Code style (no logic change)
        "refactor",  // Code restructuring (no feature/fix)
        "perf",      // Performance improvement
        "test",      // Adding or updating tests
        "build",     // Build system or dependency changes
        "ci",        // CI/CD configuration
        "chore",     // Maintenance tasks
        "revert",    // Revert a previous commit
      ],
    ],
  },
};
