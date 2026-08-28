/**
 * The empty state quotes the server's reason instead of inventing one.
 *
 * `infer_current_role` used to name the catalogue's first role for a skill set
 * that matched nothing — "Backend Engineer, 0% match" for a baker. With that
 * fixed the backend returns an empty `current_role`, which finally makes this
 * page's empty state reachable, and its hardcoded copy ("Add some skills
 * above") was the wrong story: `load()` never fires without skills, so the only
 * user who sees it is one who supplied skills that matched no role.
 *
 * The backend distinguishes the two zeros and ships the reason on
 * `current_readiness.explainability.method`. Render that.
 */

import { describe, expect, it } from 'vitest';

import { noRoleMessage } from './CareerTrajectory';

const withMethod = (method) => ({
    current_role: '',
    current_readiness: { readiness: 0.0, explainability: { method } },
    next_roles: [],
});

describe('noRoleMessage', () => {
    it('quotes the served reason for skills that matched no role', () => {
        const method =
            'every role in the catalogue scored 0 readiness — not one core skill of any '
            + 'role is held or adjacent to a held skill, so there is no best fit to report';
        expect(noRoleMessage(withMethod(method))).toBe(method);
    });

    it('quotes the other zero too, rather than collapsing them', () => {
        const method = 'no skills provided — nothing to score';
        expect(noRoleMessage(withMethod(method))).toBe(method);
    });

    it('does not tell a user who supplied skills to supply skills', () => {
        const method =
            'every role in the catalogue scored 0 readiness — not one core skill of any '
            + 'role is held or adjacent to a held skill, so there is no best fit to report';
        expect(noRoleMessage(withMethod(method))).not.toMatch(/add some skills/i);
    });

    it('falls back to a neutral sentence, never to a fabricated reason', () => {
        const neutral = 'No current role could be inferred from these skills.';
        expect(noRoleMessage({ current_role: '' })).toBe(neutral);
        expect(noRoleMessage({ current_readiness: {} })).toBe(neutral);
        expect(noRoleMessage(null)).toBe(neutral);
        expect(noRoleMessage(undefined)).toBe(neutral);
    });
});
